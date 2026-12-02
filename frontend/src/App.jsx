
import { useEffect, useRef, useState } from "react";

import {
    uploadHeadshot,
    createJob,
    subscribeToJob,
} from "./api";

import "./App.css";

function App() {
    const [file, setFile] = useState(null);
    const [prompt, setPrompt] = useState("");
    const [numThumbnails, setNumThumbnails] = useState(3);

    const [loading, setLoading] = useState(false);
    const [status, setStatus] = useState("");
    const [error, setError] = useState("");

    const [jobId, setJobId] = useState(null);
    const [thumbnails, setThumbnails] = useState([]);

    const eventSourceRef = useRef(null);

    // Close the SSE connection when the component unmounts.
    useEffect(() => {
        return () => {
            eventSourceRef.current?.close();
        };
    }, []);

    // Handle image selection.
    function handleFileChange(event) {
        const selectedFile = event.target.files?.[0];

        if (!selectedFile) return;

        if (!selectedFile.type.startsWith("image/")) {
            setFile(null);
            setError("Please select a valid image.");
            return;
        }

        if (selectedFile.size > 10 * 1024 * 1024) {
            setFile(null);
            setError("Image must be smaller than 10 MB.");
            return;
        }

        setFile(selectedFile);
        setError("");
    }

    // Add or update a thumbnail without creating duplicates.
    function updateThumbnail(data, failed = false) {
        const thumbnailId = data.thumbnail_id ?? data.id;

        const updatedThumbnail = {
            ...data,
            thumbnail_id: thumbnailId,
            failed,
        };

        setThumbnails((previous) => {
            const filtered = previous.filter(
                (item) => item.thumbnail_id !== thumbnailId
            );

            return [...filtered, updatedThumbnail];
        });
    }

    // Generate thumbnails.
    async function handleGenerate(event) {
        event.preventDefault();

        if (!file) {
            setError("Please upload your headshot first.");
            return;
        }

        if (!prompt.trim()) {
            setError("Please enter a thumbnail prompt.");
            return;
        }

        try {
            // Close any previous SSE connection.
            eventSourceRef.current?.close();
            eventSourceRef.current = null;

            setLoading(true);
            setError("");
            setThumbnails([]);
            setJobId(null);
            setStatus("Uploading your headshot...");

            // STEP 1: Upload headshot.
            const uploaded = await uploadHeadshot(file);

            if (!uploaded.url) {
                throw new Error("Headshot upload did not return a URL.");
            }

            setStatus("Creating your generation job...");

            // STEP 2: Create generation job.
            const job = await createJob({
                prompt: prompt.trim(),
                numThumbnails,
                headshotUrl: uploaded.url,
            });

            if (!job.job_id) {
                throw new Error("The backend did not return a job ID.");
            }

            setJobId(job.job_id);
            setStatus("AI is generating your thumbnails...");

            // STEP 3: Subscribe to live generation updates.
            const es = subscribeToJob(job.job_id, {
                onThumbnailReady: (data) => {
                    updateThumbnail(data, false);
                },

                onThumbnailFailed: (data) => {
                    updateThumbnail(data, true);
                },

                onJobCompleted: () => {
                    setStatus("All thumbnails processed!");
                    setLoading(false);

                    es.close();

                    if (eventSourceRef.current === es) {
                        eventSourceRef.current = null;
                    }
                },

                onError: () => {
                    setStatus(
                        "Connection interrupted. Trying to reconnect..."
                    );
                },
            });

            eventSourceRef.current = es;

        } catch (err) {
            console.error("Thumbnail generation error:", err);

            setError(err.message || "Something went wrong.");
            setStatus("");
            setLoading(false);

            eventSourceRef.current?.close();
            eventSourceRef.current = null;
        }
    }

    // Download a generated thumbnail.
    function downloadImage(url, filename) {
        if (!url) {
            setError("Image URL is not available.");
            return;
        }

        const link = document.createElement("a");

        link.href = url;
        link.download = filename;
        link.target = "_blank";
        link.rel = "noopener noreferrer";

        document.body.appendChild(link);
        link.click();
        link.remove();
    }

    return (
        <div className="app">

            {/* HEADER */}
            <header className="header">
                <div className="logo">
                    <span className="logo-icon">✦</span>
                    ThumbnailMaker
                </div>

                <span className="header-tag">
                    AI POWERED
                </span>
            </header>

            {/* MAIN CONTENT */}
            <main className="container">

                {/* HERO SECTION */}
                <section className="hero">
                    <span className="eyebrow">
                        CREATE WITH AI
                    </span>

                    <h1>
                        Create stunning
                        <span> YouTube thumbnails.</span>
                    </h1>

                    <p>
                        Upload your photo, describe your idea,
                        and let AI create eye-catching thumbnails.
                    </p>
                </section>

                {/* GENERATOR FORM */}
                <form
                    className="generator-card"
                    onSubmit={handleGenerate}
                >

                    {/* STEP 1: UPLOAD HEADSHOT */}
                    <div className="section-heading">
                        <span>01</span>
                        <h2>Upload your headshot</h2>
                    </div>

                    <label className="upload-area">
                        <input
                            type="file"
                            accept="image/png,image/jpeg,image/webp"
                            onChange={handleFileChange}
                            hidden
                        />

                        <div className="upload-icon">↑</div>

                        {file ? (
                            <>
                                <strong>{file.name}</strong>
                                <small>Image selected successfully</small>
                            </>
                        ) : (
                            <>
                                <strong>
                                    Click to upload your photo
                                </strong>

                                <small>
                                    PNG, JPG or WEBP (maximum 10 MB)
                                </small>
                            </>
                        )}
                    </label>

                    {/* STEP 2: PROMPT */}
                    <div className="section-heading">
                        <span>02</span>
                        <h2>Describe your thumbnail</h2>
                    </div>

                    <textarea
                        className="prompt-input"
                        placeholder="Example: Create a professional YouTube thumbnail about learning Python programming..."
                        value={prompt}
                        onChange={(e) => setPrompt(e.target.value)}
                        rows={5}
                    />

                    {/* STEP 3: QUANTITY */}
                    <div className="section-heading">
                        <span>03</span>
                        <h2>Choose thumbnail quantity</h2>
                    </div>

                    <div className="quantity-options">
                        {[1, 2, 3].map((number) => (
                            <button
                                type="button"
                                key={number}
                                className={
                                    numThumbnails === number
                                        ? "quantity-btn active"
                                        : "quantity-btn"
                                }
                                onClick={() => setNumThumbnails(number)}
                            >
                                {number}
                                {number === 1
                                    ? " Thumbnail"
                                    : " Thumbnails"}
                            </button>
                        ))}
                    </div>

                    {/* GENERATE BUTTON */}
                    <button
                        className="generate-btn"
                        type="submit"
                        disabled={loading}
                    >
                        {loading
                            ? "Generating..."
                            : "✦ Generate Thumbnails"}
                    </button>

                    {/* ERROR MESSAGE */}
                    {error && (
                        <div className="error-message">
                            {error}
                        </div>
                    )}

                    {/* STATUS MESSAGE */}
                    {status && (
                        <div className="status-message">
                            {status}
                        </div>
                    )}

                </form>

                {/* RESULTS SECTION */}
                {(thumbnails.length > 0 || loading) && (
                    <section className="results-section">

                        <div className="results-heading">
                            <div>
                                <span className="eyebrow">
                                    YOUR CREATIONS
                                </span>

                                <h2>Generated thumbnails</h2>
                            </div>

                            {jobId && (
                                <span className="job-id">
                                    Job: {jobId.slice(0, 8)}
                                </span>
                            )}
                        </div>

                        {/* LOADING INDICATOR */}
                        {loading && (
                            <div className="loading-box">
                                <div className="spinner"></div>

                                <p>
                                    Your thumbnails are being generated...
                                </p>
                            </div>
                        )}

                        {/* THUMBNAIL CARDS */}
                        <div className="thumbnail-grid">

                            {thumbnails.map((thumbnail) => {
                                const imageUrl =
                                    thumbnail.variants?.large ||
                                    thumbnail.imagekit_url;

                                return (
                                    <div
                                        className="thumbnail-card"
                                        key={thumbnail.thumbnail_id}
                                    >

                                        {thumbnail.failed ? (
                                            <div className="failed-box">
                                                <h3>
                                                    Generation failed
                                                </h3>

                                                <p>
                                                    {thumbnail.error_message ||
                                                        "Something went wrong while generating this thumbnail."}
                                                </p>
                                            </div>
                                        ) : (
                                            <>
                                                {imageUrl ? (
                                                    <img
                                                        src={imageUrl}
                                                        alt={
                                                            thumbnail.style_name ||
                                                            "Generated thumbnail"
                                                        }
                                                    />
                                                ) : (
                                                    <div className="failed-box">
                                                        <p>
                                                            Image URL is not available.
                                                        </p>
                                                    </div>
                                                )}

                                                <div className="thumbnail-info">

                                                    <h3>
                                                        {thumbnail.style_name
                                                            ?.replaceAll("_", " ")
                                                            .replace(/\b\w/g, (c) =>
                                                                c.toUpperCase()
                                                            )}
                                                    </h3>

                                                    <span className="success-tag">
                                                        Completed
                                                    </span>

                                                    <button
                                                        type="button"
                                                        className="download-btn"
                                                        disabled={!imageUrl}
                                                        onClick={() =>
                                                            downloadImage(
                                                                imageUrl,
                                                                `${thumbnail.style_name || "thumbnail"}.png`
                                                            )
                                                        }
                                                    >
                                                        ↓ Download
                                                    </button>

                                                </div>
                                            </>
                                        )}

                                    </div>
                                );
                            })}

                        </div>

                    </section>
                )}

            </main>

            {/* FOOTER */}
            <footer className="footer">
                Made with ✦ using AI
            </footer>

        </div>
    );
}

export default App;
