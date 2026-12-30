from flask import Flask, request, jsonify, send_file
import os
import uuid
from io import BytesIO
from werkzeug.utils import secure_filename
import psycopg2
import boto3
from botocore.client import Config

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024

def get_db_connection():
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "postgres"),
        database=os.getenv("DB_NAME", "noticeboard"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", "postgres")
    )

def get_minio_client():
    return boto3.client(
        "s3",
        endpoint_url="http://" + os.getenv("MINIO_ENDPOINT", "minio:9000"),
        aws_access_key_id=os.getenv("MINIO_ACCESS_KEY"),
        aws_secret_access_key=os.getenv("MINIO_SECRET_KEY"),
        config=Config(signature_version="s3v4"),
        region_name="us-east-1"
    )

def initialize_file_table():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS uploaded_files (
            id SERIAL PRIMARY KEY,
            filename VARCHAR(255) NOT NULL,
            object_key VARCHAR(500) NOT NULL UNIQUE,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    cur.close()
    conn.close()

@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "healthy"}), 200

@app.route("/api/notices", methods=["GET"])
def get_notices():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT id, title, content FROM notices ORDER BY id DESC"
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()

    return jsonify([
        {"id": r[0], "title": r[1], "content": r[2]}
        for r in rows
    ])

@app.route("/api/notices", methods=["POST"])
def add_notice():
    data = request.get_json()
    title = data.get("title") if data else None
    content = data.get("content") if data else None

    if not title or not content:
        return jsonify({"error": "Title and content required"}), 400

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO notices (title, content) VALUES (%s, %s) RETURNING id",
        (title, content)
    )
    notice_id = cur.fetchone()[0]
    conn.commit()
    cur.close()
    conn.close()

    return jsonify({"message": "Notice added", "id": notice_id}), 201

@app.route("/api/files", methods=["GET"])
def get_files():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT id, filename FROM uploaded_files ORDER BY uploaded_at DESC"
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()

    return jsonify([
        {
            "id": row[0],
            "filename": row[1],
            "download_url": f"/api/files/{row[0]}/download"
        }
        for row in rows
    ])

@app.route("/api/files", methods=["POST"])
def upload_file():
    uploaded = request.files.get("file")

    if not uploaded or not uploaded.filename:
        return jsonify({"error": "Please select a file"}), 400

    filename = secure_filename(uploaded.filename)
    if not filename:
        return jsonify({"error": "Invalid filename"}), 400

    object_key = str(uuid.uuid4()) + "_" + filename
    client = get_minio_client()
    bucket = os.getenv("MINIO_BUCKET", "noticeboard-files")

    try:
        client.upload_fileobj(
            uploaded,
            bucket,
            object_key,
            ExtraArgs={"ContentType": uploaded.content_type or "application/octet-stream"}
        )

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO uploaded_files (filename, object_key) VALUES (%s, %s) RETURNING id",
            (filename, object_key)
        )
        file_id = cur.fetchone()[0]
        conn.commit()
        cur.close()
        conn.close()

        return jsonify({
            "message": "File uploaded successfully",
            "id": file_id,
            "filename": filename
        }), 201

    except Exception as error:
        try:
            client.delete_object(Bucket=bucket, Key=object_key)
        except Exception:
            pass
        app.logger.exception("File upload failed")
        return jsonify({"error": "File upload failed"}), 500

@app.route("/api/files/<int:file_id>/download", methods=["GET"])
def download_file(file_id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT filename, object_key FROM uploaded_files WHERE id = %s",
        (file_id,)
    )
    row = cur.fetchone()
    cur.close()
    conn.close()

    if not row:
        return jsonify({"error": "File not found"}), 404

    filename, object_key = row
    client = get_minio_client()
    bucket = os.getenv("MINIO_BUCKET", "noticeboard-files")

    try:
        response = client.get_object(Bucket=bucket, Key=object_key)
        content = response["Body"].read()
        return send_file(
            BytesIO(content),
            download_name=filename,
            as_attachment=True
        )
    except Exception:
        app.logger.exception("File download failed")
        return jsonify({"error": "Unable to download file"}), 500

if __name__ == "__main__":
    initialize_file_table()
    app.run(host="0.0.0.0", port=5000)
