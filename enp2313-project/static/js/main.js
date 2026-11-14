console.log("Loaded Main.js");

//request for db
const classificationRequestButton = document.getElementById('classification-request');

//upload button on the classification page
if (classificationRequestButton) {classificationRequestButton.addEventListener('click', uploadImage);}
let uploadInProgress = false;
let readyForNextImage = false;

async function uploadImage() {
    //this will block uploads preventing multiple uploads at the same time
    if (uploadInProgress) return;

    if (readyForNextImage) {imageInput.click(); return}

    const file = imageInput.files[0]; results.style.display = 'flex'; confidenceEstimate.textContent = '';

    if (!file) {classificationLabel.textContent = 'Choose an image first.'; return;}

    uploadInProgress = true; classificationLabel.textContent = 'Classifying and saving image...';

    try {const imageData = new FormData(); imageData.append('image', file);
        const response = await fetch('/upload', {method: 'POST', body: imageData});
        const data = await response.json();

        //keep the response matched to the current image
        if (imageInput.files[0] !== file) return;

        //offer another image after a save or when this file cannot be used
        if (data.saved === true || response.status === 400 || response.status === 415) {readyForNextImage = true; classificationRequestButton.textContent = 'Choose Another Image'}
        if (!response.ok) {throw new Error(data.detail || `Server returned status ${response.status}`)}

        const displayNames = {"capacitor banks": "Capacitor Bank", "circuit breakers": "Circuit Breaker", "regulator": "Regulator", "switchgear": "Switchgear", "transformer": "Transformer"};
        const prediction = displayNames[data.prediction] ?? data.prediction;

        if (data.classification === "unclassified") {classificationLabel.innerText = `Classification: Unclassified | Prediction: ${prediction}\n` + "*Confidence below threshold - Saved for review*";}
            else {classificationLabel.textContent = `Classification: ${prediction} | Saved asset ID: ${data.id}`}
            confidenceEstimate.textContent = `Confidence: ${(data.confidence * 100).toFixed(1)}%`}

        catch (error) {if (imageInput.files[0] !== file) return;
        classificationLabel.textContent = `Upload failed: ${error.message}`;
        confidenceEstimate.textContent = '';
        console.error('Upload error:', error)}

     finally {uploadInProgress = false}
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
        const file = event.target.files[0];
        if (!file) return;

        readyForNextImage = false; classificationRequestButton.textContent = 'Classify Image';
        classificationLabel.textContent = 'Image selected. Click Classify Image to upload.'; confidenceEstimate.textContent = '';
        const reader = new FileReader();
        reader.onload = () => {if (imageInput.files[0] !== file) return;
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
                asset.id, asset.classification, asset.prediction, confidence, asset.latitude, asset.longitude, asset.timestamp, asset.file_path];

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
