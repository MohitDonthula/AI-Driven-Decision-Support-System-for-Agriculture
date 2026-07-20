function loadMarketPrices(lang = 'en') {
    fetch('/market-prices')
        .then(response => response.json())
        .then(async data => {
            let html = "<h3>Market Prices</h3><ul>";
            for (let crop in data) {
                let displayCrop = crop;
                // Translate crop name if language is not English
                if (lang !== 'en') {
                    try {
                        let res = await fetch(`/translate/${lang}/${encodeURIComponent(crop)}`);
                        let json = await res.json();
                        displayCrop = json.translated;
                    } catch (e) {
                        console.error("Translation failed for", crop, e);
                    }
                }
                html += `<li>${displayCrop}: ${data[crop].price} (${data[crop].market})</li>`;
            }
            html += "</ul>";

            const container = document.getElementById("market-prices");
            if (container) {
                container.innerHTML = html;
            }
        })
        .catch(err => {
            console.error("Failed to load market prices:", err);
        });
}

// Call with default English on page load
window.onload = () => loadMarketPrices();