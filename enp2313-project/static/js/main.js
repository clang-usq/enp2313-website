console.log("Loaded Main.js");

//request for db
const classificationRequestButton = document.getElementById('classification-request');

//upload button on the classification page
if (classificationRequestButton) {classificationRequestButton.addEventListener('click', uploadImage);}
let uploadInProgress = false;
let readyForNextImage = false;

const displayNames = {'capacitor banks': 'Capacitor Bank', 'circuit breakers': 'Circuit Breaker', 'regulator': 'Regulator', 'switchgear': 'Switchgear', 'transformer': 'Transformer'};
async function uploadImage() {
    if (uploadInProgress) return;
    if (readyForNextImage) {imageInput.click(); return}

    const files = Array.from(imageInput.files);
    const batch = files.length > 1;
    const cards = document.querySelectorAll('#image-preview-grid .image-result');

    results.style.display = 'flex'; confidenceEstimate.textContent = '';

    if (!files.length) {classificationLabel.textContent = 'Choose an image first.'; return}

    uploadInProgress = true; imageInput.disabled = true; classificationRequestButton.disabled = true; let saved = 0;

    try {for (const [i, file] of files.entries()) {
            const output = batch ? cards[i] : classificationLabel;
            classificationLabel.textContent = `Processing ${i + 1} of ${files.length}…`;
            output.textContent = 'Classifying…';

            try {const form = new FormData(); form.append('image', file);

                let uploadUrl = '/upload';
                const card = batch ? output.closest('figure') : null;

                if (/\.(heic|heif)$/i.test(file.name)) {
                    const thumbnail = card?.querySelector('img');
                    const canDisplay = thumbnail
                        && await thumbnail.decode().then(() => true, () => false);

                    if (!canDisplay) uploadUrl += '?heif_preview=true';
                }

                const response = await fetch(uploadUrl, { method: 'POST', body: form });
                const data = await response.json();

                if (!response.ok) {
                    if ([400, 415].includes(response.status)) readyForNextImage = true;
                    throw new Error(data.detail || `Server returned ${response.status}`);
                }

                if (card && data.preview_url) {
                    const preview = document.createElement('img'); preview.src = data.preview_url; preview.alt = file.name;
                    preview.width = 140; card.querySelector('img')?.remove(); card.prepend(preview)}

                if (!batch && data.preview_url) {image.src = data.preview_url; image.alt = file.name; image.hidden = false}

                const prediction = displayNames[data.prediction] ?? data.prediction;
                const confidence = `Confidence: ${(data.confidence * 100).toFixed(1)}%`;
                const label = data.classification === 'unclassified'
                    ? `Classification: Unclassified | Prediction: ${prediction}\n*Confidence below threshold - Saved for review*`
                    : `Classification: ${prediction}`;
                const id = `Saved asset ID: ${data.id}`;

                if (batch) {output.innerText = `${label}\n${confidence}\n${id}`}
                    else {
                    output.innerText = data.classification === 'unclassified'
                        ? label
                        : `${label} | ${id}`;
                    confidenceEstimate.textContent = confidence;
                }

                saved++;
                readyForNextImage = true;
            } catch (error) {
                // Show the error on this photo and continue with the next one.
                output.textContent = `Upload failed: ${error.message}`;
            }
        }

        if (batch) {
            classificationLabel.textContent = `${saved} of ${files.length} images saved.`;
            readyForNextImage = true;
        }

        if (readyForNextImage) {
            classificationRequestButton.textContent = batch
                ? 'Choose More Images'
                : 'Choose Another Image';
        }
    } finally {
        uploadInProgress = false;
        imageInput.disabled = false;
        classificationRequestButton.disabled = false;
    }
}

//image constants 
const image = document.getElementById('image');
const imageInput = document.getElementById('load-image');

//Results box
const results = document.querySelector('.results');

//confidence element
const confidenceEstimate = document.getElementById('confidence');
//class element
const classificationLabel = document.getElementById('classification');

//Show the selected image before uploading it
if (image && imageInput) {
    imageInput.addEventListener('change', (event) => {
        const files = event.target.files;
if (!files.length) return;

const grid = document.getElementById('image-preview-grid');
const isBatch = files.length > 1;

grid.replaceChildren();
grid.hidden = !isBatch;
image.closest('.card').hidden = isBatch;

if (isBatch) {
    readyForNextImage = false;
    classificationRequestButton.textContent = `Classify ${files.length} Images`;
    classificationLabel.textContent = `${files.length} images selected.`;
    confidenceEstimate.textContent = '';
    results.style.display = 'flex';

    for (const file of files) {
        const card = document.createElement('figure');
        const thumbnail = document.createElement('img');
        const filename = document.createElement('figcaption');
        const result = document.createElement('p');

        filename.textContent = file.name;
        result.className = 'image-result';
        result.textContent = 'Ready to classify';

        thumbnail.alt = '';
        thumbnail.width = 140;
        const previewUrl = URL.createObjectURL(file);
        thumbnail.onload = () => URL.revokeObjectURL(previewUrl);
        thumbnail.onerror = () => {
            URL.revokeObjectURL(previewUrl);
            thumbnail.remove();
        };
        thumbnail.src = previewUrl;

        card.append(thumbnail, filename, result);
        grid.append(card);
    }

    return;
}
        const file = event.target.files[0];
        if (!file) return;

        readyForNextImage = false; classificationRequestButton.textContent = 'Classify Image';
        classificationLabel.textContent = 'Image selected. Click Classify Image to upload.'; confidenceEstimate.textContent = '';
        const reader = new FileReader();
        reader.onload = () => {
            if (imageInput.files[0] !== file) return;
            if (readyForNextImage && /\.(heic|heif)$/i.test(file.name)) return;
            image.src = reader.result;
            image.hidden = false;
            results.style.display = 'flex'}; reader.readAsDataURL(file)
    })
}

//this is the asset database summary page .js
//pull saved asset records from the Python API.
async function loadAssets(page = 1) {
    const status = document.getElementById('database-status');
    const tableBody = document.getElementById('asset-table-body');
    const previousButton = document.getElementById('previous-page');
    const nextButton = document.getElementById('next-page');
    const pageInfo = document.getElementById('page-info');

    //stop here if this page does not contain the database table and controls.
    if (!status || !tableBody || !previousButton || !nextButton || !pageInfo) return;
    
    //remember the button states in case loading fails.
    const previousWasDisabled = previousButton.disabled;
    const nextWasDisabled = nextButton.disabled;

    //prevent more page clicks while the request is running.
    previousButton.disabled = true;
    nextButton.disabled = true;
    status.textContent = 'Loading saved assets...';
    try {
        const response = await fetch(`/api/assets?page=${page}&page_size=25`);

        if (!response.ok) {
            throw new Error(`Server returned status ${response.status}`);
        }

        const data = await response.json();
        const assets = data.items;

        //show the current page and total number of pages.
        pageInfo.textContent = data.total === 0
            ? 'No pages'
            : `Page ${data.page} of ${data.total_pages}`;

        //disable buttons when there is no previous or next page.
        previousButton.disabled = data.total === 0 || data.page <= 1;
        nextButton.disabled = data.total === 0 || data.page >= data.total_pages;

        //load the requested page when a button is clicked.
        previousButton.onclick = () => loadAssets(data.page - 1);
        nextButton.onclick = () => loadAssets(data.page + 1);

        //clear the previous rows before displaying this page.
        tableBody.replaceChildren();

        if (assets.length === 0) {
            status.textContent = 'No assets have been saved yet.';
            return;
        }

        for (const asset of assets) {
            const row = tableBody.insertRow();

            // Convert confidence from a fraction into a percentage.
            const confidence = asset.confidence == null
                ? '—'
                : `${(asset.confidence * 100).toFixed(1)}%`;

            const values = [
                asset.id, asset.classification, asset.prediction, confidence, asset.latitude, asset.longitude, asset.saved_local, asset.file_path];

            // Add each database value as plain text.
            for (const value of values) {
                row.insertCell().textContent = value ?? '—';
            }
        }

        status.textContent = `Showing ${assets.length} of ${data.total} saved asset records.`;
    } catch (error) {
        previousButton.disabled = previousWasDisabled;
        nextButton.disabled = nextWasDisabled;
        status.textContent = `Unable to load saved assets: ${error.message}`;
        console.error('Database loading error:', error);
    }
}

loadAssets();
