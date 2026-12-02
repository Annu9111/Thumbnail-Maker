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
