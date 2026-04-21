from fastapi import FastAPI, UploadFile, File
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel
from typing import List, Dict, Optional
import uuid
from datetime import datetime

app = FastAPI(title="Emotion Annotation System")

class EmotionLabel(BaseModel):
    start_time: float
    end_time: float
    emotion: str
    intensity: int
    notes: Optional[str] = None

class AnnotationTask(BaseModel):
    task_id: str
    filename: str
    file_type: str
    labels: List[EmotionLabel] = []
    status: str = "pending"

tasks: Dict[str, AnnotationTask] = {}

@app.get("/", response_class=HTMLResponse)
async def index():
    return """
<!DOCTYPE html>
<meta charset="utf-8">
<title>情感标注系统</title>
<h1>音视频情感标注</h1>
<input type="file" id="file" accept="audio/*,video/*">
<button onclick="upload()">上传文件</button>
<div id="status"></div>
<button onclick="export_json()">导出标注结果</button>
<script>
let task_id = null;
async function upload() {
    const fd = new FormData();
    fd.append("file", document.getElementById("file").files[0]);
    const res = await fetch("/upload", { method: "POST", body: fd });
    const data = await res.json();
    task_id = data.task_id;
    document.getElementById("status").innerText = "任务ID：" + task_id;
}
async function export_json() {
    const res = await fetch("/export/" + task_id);
    const data = await res.json();
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "annotation_" + task_id + ".json";
    a.click();
}
</script>
"""

@app.post("/upload")
async def upload(file: UploadFile = File(...)):
    tid = str(uuid.uuid4())
    tasks[tid] = AnnotationTask(
        task_id=tid,
        filename=file.filename,
        file_type=file.content_type.split("/")[0] if file.content_type else "unknown"
    )
    return {"task_id": tid, "status": "created"}

@app.get("/export/{task_id}")
async def export(task_id: str):
    if task_id not in tasks:
        return JSONResponse({"error": "task not found"}, status_code=404)
    task = tasks[task_id]
    return {
        "task_id": task.task_id,
        "filename": task.filename,
        "file_type": task.file_type,
        "labels": [label.dict() for label in task.labels],
        "annotated_at": datetime.now().isoformat()
    }