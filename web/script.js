const form = document.getElementById("noticeForm");
const titleInput = document.getElementById("title");
const contentInput = document.getElementById("content");
const message = document.getElementById("message");
const noticeList = document.getElementById("noticelist");

const uploadForm = document.getElementById("uploadForm");
const fileInput = document.getElementById("fileInput");
const uploadMessage = document.getElementById("uploadMessage");
const fileList = document.getElementById("fileList");

async function loadNotices() {
    try {
        const response = await fetch("/api/notices");
        if (!response.ok) throw new Error();

        const notices = await response.json();
        noticeList.replaceChildren();

        if (notices.length === 0) {
            noticeList.textContent = "No notices available.";
            return;
        }

        notices.forEach(notice => {
            const item = document.createElement("div");
            const heading = document.createElement("h3");
            const details = document.createElement("p");

            heading.textContent = notice.title;
            details.textContent = notice.content;

            item.append(heading, details);
            noticeList.appendChild(item);
        });
    } catch {
        noticeList.textContent = "Unable to load notices.";
    }
}

form.addEventListener("submit", async (event) => {
    event.preventDefault();

    try {
        const response = await fetch("/api/notices", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                title: titleInput.value,
                content: contentInput.value
            })
        });

        const result = await response.json();
        if (!response.ok) throw new Error(result.error || "Submission failed");

        message.textContent = "Notice added successfully!";
        form.reset();
        await loadNotices();
    } catch (error) {
        message.textContent = error.message;
    }
});

async function loadFiles() {
    try {
        const response = await fetch("/api/files");
        if (!response.ok) throw new Error();

        const files = await response.json();
        fileList.replaceChildren();

        if (files.length === 0) {
            fileList.textContent = "No files uploaded yet.";
            return;
        }

        files.forEach(file => {
            const link = document.createElement("a");
            link.textContent = file.filename;
            link.href = file.download_url;
            fileList.appendChild(link);
            fileList.appendChild(document.createElement("br"));
        });
    } catch {
        fileList.textContent = "Unable to load files.";
    }
}

uploadForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    if (!fileInput.files.length) return;

    try {
        const data = new FormData();
        data.append("file", fileInput.files[0]);

        const response = await fetch("/api/files", {
            method: "POST",
            body: data
        });

        const result = await response.json();
        if (!response.ok) throw new Error(result.error || "Upload failed");

        uploadMessage.textContent = "File uploaded successfully!";
        uploadForm.reset();
        await loadFiles();
    } catch (error) {
        uploadMessage.textContent = error.message;
    }
});

loadNotices();
loadFiles();
