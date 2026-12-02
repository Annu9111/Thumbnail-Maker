
const API_BASE = "/api";

// Upload the user's headshot to the backend.
export async function uploadHeadshot(file) {
    const form = new FormData();
    form.append("file", file);

    const res = await fetch(`${API_BASE}/upload_headshot`, {
        method: "POST",
        body: form,
    });

    if (!res.ok) {
        throw new Error(`Upload failed! HTTP status: ${res.status}`);
    }

    return res.json();
}


// Create a thumbnail generation job.
export async function createJob({ prompt, numThumbnails, headshotUrl }) {
    const res = await fetch(`${API_BASE}/jobs`, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify({
            prompt: prompt,
            num_thumbnails: numThumbnails,
            headshot_url: headshotUrl,
        }),
    });

    if (!res.ok) {
        throw new Error(`Job creation failed! HTTP status: ${res.status}`);
    }

    return res.json();
}


// Listen for thumbnail generation updates using Server-Sent Events.
export function subscribeToJob(
    jobId,
    {
        onThumbnailReady,
        onThumbnailFailed,
        onJobCompleted,
        onError,
    }
) {
    const es = new EventSource(`${API_BASE}/jobs/${jobId}/stream`);

    // A thumbnail was generated and uploaded successfully.
    es.addEventListener("thumbnail_ready", (event) => {
        const data = JSON.parse(event.data);
        onThumbnailReady?.(data);
    });

    // One thumbnail failed to generate.
    es.addEventListener("thumbnail_failed", (event) => {
        const data = JSON.parse(event.data);
        onThumbnailFailed?.(data);
    });

    // All thumbnails have reached a final status.
    es.addEventListener("job_completed", (event) => {
        const data = JSON.parse(event.data);
        onJobCompleted?.(data);
        es.close();
    });

    es.onerror = (error) => {
        onError?.(error);
    };

    return es;
}
