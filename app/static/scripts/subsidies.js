async function loadSubsidies(lang = 'en') {
    try {
        const response = await fetch('/subsidies');
        const data = await response.json();

        let html = "<h3>Subsidies</h3><ul>";

        for (let crop in data) {
            let displayCrop = crop;
            let displayText = data[crop].join(', ');

            // Translate crop name and subsidies if language is not English
            if (lang !== 'en') {
                try {
                    // Translate crop name
                    let cropRes = await fetch(`/translate/${lang}/${encodeURIComponent(crop)}`);
                    let cropJson = await cropRes.json();
                    displayCrop = cropJson.translated;

                    // Translate subsidies text
                    let textRes = await fetch(`/translate/${lang}/${encodeURIComponent(displayText)}`);
                    let textJson = await textRes.json();
                    displayText = textJson.translated;

                } catch (e) {
                    console.error("Translation failed for", crop, e);
                }
            }

            html += `<li>${displayCrop}: ${displayText}</li>`;
        }

        const container = document.getElementById("subsidies");
        if (container) container.innerHTML = html;

    } catch (err) {
        console.error("Failed to load subsidies:", err);
    }
}

// Call on page load
window.onload = function() {
    loadMarketPrices();
    loadSubsidies();
};
