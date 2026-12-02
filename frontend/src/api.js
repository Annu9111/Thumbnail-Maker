const API_BASE = "/api";

export async function uploadheadshot(file){
    const form = new FormData();
    form.append("file", file);
    const res=await fetch(`${API_BASE}/uploadheadshot`, {
        method: "POST",
        body: form,
    });
    if (!res.ok) {
        throw new Error(`HTTP error! status: ${res.status}`);
    }
    return res.json();
}

export async function createjob({prompt,numthumbnails, headshotUrl}){
    const res=await fetch(`${API_BASE}/jobs`, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify({prompt,numthumbnails, headshotUrl}),
    });
    if (!res.ok) {
        throw new Error(`HTTP error! status: ${res.status}`);
    }
    return res.json();

}

export async function subscribeToJob(jobId,{onThumbnailReady,onJobfailed,onJobCompleted,onError}
){
    const es = new EventSource(`${API_BASE}/jobs/${jobId}/stream`); 
    es.addEventListener("thumbnail_ready", (event) => {
        const data = JSON.parse(event.data);
        onThumbnailReady(data);
    });
    es.addEventListener("job_failed", (event) => {
        const data = JSON.parse(event.data);
        onJobfailed(data);
    });
    es.addEventListener("job_completed", (event) => {
        const data = JSON.parse(event.data);
        onJobCompleted(data);
    });
    es.onerror = (error) => {
        onError(error);
    };
    return es;
}
