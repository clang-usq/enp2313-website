console.log("Loaded Main.js");

//request for db
const classificationRequestButton = document.getElementById('classification-request');

//upload button on the classification page
if (classificationRequestButton) {classificationRequestButton.addEventListener('click', uploadImage);}
let uploadInProgress = false;

async function uploadImage() {
    //this will block uploads preventing multiple uploads at the same time
    if (uploadInProgress) return;

    const file = imageInput.files[0]; results.style.display = 'flex'; confidenceEstimate.textContent = '';

    if (!file) {classificationLabel.textContent = 'Choose an image first.'; return;}

    uploadInProgress = true; classificationLabel.textContent = 'Classifying and saving image...';

    try {const imageData = new FormData(); imageData.append('image', file);
        const response = await fetch('/upload', {method: 'POST', body: imageData});
        const data = await response.json();

        //keep the response matched to the current image.
        if (imageInput.files[0] !== file) return;

        if (!response.ok) {throw new Error(data.detail || `Server returned status ${response.status}`)}

        classificationLabel.textContent = `Classification: ${data.classification} | Saved asset ID: ${data.id}`;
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
async function loadAssets() {
    const status = document.getElementById('database-status');
    const tableBody = document.getElementById('asset-table-body');

    //stop here if this page does not contain the database table.
    if (!status || !tableBody) return;

    try {
        const response = await fetch('/api/assets');

        if (!response.ok) {
            throw new Error(`Server returned status ${response.status}`);
        }

        const assets = await response.json();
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
                asset.id,
                asset.classification,
                confidence,
                asset.latitude,
                asset.longitude,
                asset.timestamp,
                asset.file_path
            ];

            // Add each database value as plain text.
            for (const value of values) {
                row.insertCell().textContent = value ?? '—';
            }
        }

        status.textContent = `${assets.length} saved asset record(s).`;
    } catch (error) {
        status.textContent = `Unable to load saved assets: ${error.message}`;
        console.error('Database loading error:', error);
    }
}

loadAssets();


