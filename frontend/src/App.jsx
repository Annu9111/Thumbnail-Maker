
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

    // Close SSE connection when component unmounts
    useEffect(() => {
        return () => {
            eventSourceRef.current?.close();
        };
    }, []);

    // Handle image selection
    function handleFileChange(event) {
        const selectedFile = event.target.files?.[0];

        if (!selectedFile) return;

        if (!selectedFile.type.startsWith("image/")) {
            setError("Please select a valid image.");
            return;
        }

        if (selectedFile.size > 10 * 1024 * 1024) {
            setError("Image must be smaller than 10 MB.");
            return;
        }

        setFile(selectedFile);
        setError("");
    }

    // Generate thumbnails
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
            eventSourceRef.current?.close();

            setLoading(true);
            setError("");
            setThumbnails([]);
            setJobId(null);
            setStatus("Uploading your headshot...");

            // STEP 1: Upload headshot
            const uploaded = await uploadHeadshot(file);

            setStatus("Creating your generation job...");

            // STEP 2: Create job
            const job = await createJob({
                prompt,
                numThumbnails,
                headshotUrl: uploaded.url,
            });

            setJobId(job.job_id);
            setStatus("AI is generating your thumbnails...");

            // STEP 3: Subscribe to SSE updates
            const es = subscribeToJob(job.job_id, {
                onThumbnailReady: (data) => {
                    setThumbnails((previous) => {
                        const filtered = previous.filter(
                            (item) =>
                                item.thumbnail_id !== data.thumbnail_id
                        );

                        return [...filtered, data];
                    });
                },

                onThumbnailFailed: (data) => {
                    setThumbnails((previous) => [
                        ...previous,
                        {
                            ...data,
                            failed: true,
                        },
                    ]);
                },

                onJobCompleted: () => {
                    setStatus("All thumbnails processed!");
                    setLoading(false);
                    esClose();
                },

                onError: () => {
                    setStatus(
                        "Connection interrupted. Trying to reconnect..."
                    );
                },
            });

            eventSourceRef.current = es;

            function esClose() {
                es.close();
                eventSourceRef.current = null;
            }

        } catch (err) {
            console.error(err);
            setError(err.message || "Something went wrong.");
            setStatus("");
            setLoading(false);
        }
    }

    // Download generated thumbnail
    function downloadImage(url, filename) {
        const link = document.createElement("a");

        link.href = url;
        link.download = filename;
        link.target = "_blank";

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

            {/* HERO */}
            <main className="container">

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

                {/* FORM */}
                <form
                    className="generator-card"
                    onSubmit={handleGenerate}
                >

                    <div className="section-heading">
                        <span>01</span>
                        <h2>Upload your headshot</h2>
                    </div>

                    <label className="upload-area">
                        <input
                            type="file"
                            accept="image/*"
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
                                onClick={() =>
                                    setNumThumbnails(number)
                                }
                            >
                                {number}
                                {number === 1
                                    ? " Thumbnail"
                                    : " Thumbnails"}
                            </button>
                        ))}
                    </div>

                    <button
                        className="generate-btn"
                        type="submit"
                        disabled={loading}
                    >
                        {loading
                            ? "Generating..."
                            : "✦ Generate Thumbnails"}
                    </button>

                    {error && (
                        <div className="error-message">
                            {error}
                        </div>
                    )}

                    {status && (
                        <div className="status-message">
                            {status}
                        </div>
                    )}

                </form>

                {/* RESULTS */}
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

                        {loading && (
                            <div className="loading-box">
                                <div className="spinner"></div>
                                <p>
                                    Your thumbnails are being generated...
                                </p>
                            </div>
                        )}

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
                                                <h3>Generation failed</h3>
                                                <p>
                                                    {thumbnail.error_message}
                                                </p>
                                            </div>
                                        ) : (
                                            <>
                                                <img
                                                    src={imageUrl}
                                                    alt={thumbnail.style_name}
                                                />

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
                                                        className="download-btn"
                                                        onClick={() =>
                                                            downloadImage(
                                                                imageUrl,
                                                                `${thumbnail.style_name}.png`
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
