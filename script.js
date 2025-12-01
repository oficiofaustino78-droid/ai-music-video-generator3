document.getElementById("generateBtn").addEventListener("click", async () => {
    const lyrics = document.getElementById("lyrics").value.trim();
    const style = document.getElementById("style").value;

    if (!lyrics) {
        alert("Coloca a letra aí, chefe!");
        return;
    }

    const btn = document.getElementById("generateBtn");
    const loading = document.getElementById("loading");
    const result = document.getElementById("result");

    btn.disabled = true;
    loading.classList.remove("hidden");
    result.classList.add("hidden");

    try {
        const res = await fetch("/generate", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ lyrics, style })
        });

        const data = await res.json();

        if (data.error) throw new Error(data.error);

        document.querySelector("#result video").src = data.video_url;
        document.getElementById("downloadVideo").href = data.video_url;
        document.getElementById("downloadAudio").href = data.audio_url;

        result.classList.remove("hidden");
    } catch (err) {
        alert("Deu ruim: " + err.message);
    } finally {
        btn.disabled = false;
        loading.classList.add("hidden");
    }
});