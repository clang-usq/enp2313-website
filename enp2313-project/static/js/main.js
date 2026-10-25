console.log("Loaded Main.js");

//request for db
const classificationRequestButton = document.getElementById('classification-request');

classificationRequestButton.addEventListener('click', () => {
    console.log("Image classification has been sent to the backend for processing.");
    apiExample();
});

//image constants 
const image = document.getElementById('image');
const imageInput = document.getElementById('load-image');

//Results box
const results = document.querySelector('.results');

//confidence element
const confidenceEstimate = document.getElementById('confidence');
//class element
const classificationLabel = document.getElementById('classification');

if (image && imageInput) {
    imageInput.addEventListener('change', (event) => {

        //Grab first file
        const file = event.target.files[0];

        //return if nothing selected return 
        if (!file) return;

        //use filereader api to handle serving to backend ///TODO
        const reader = new FileReader();
        reader.onload = () => {
            image.src = reader.result;
            image.hidden = false;
            results.style.display = 'flex';
            
            //I need to add the SQL input here but the code is in python
        };
        reader.readAsDataURL(file);
    });
}

async function apiExample(){
    await fetch('/api/example-endpoint')
        .then(response => response.json())
        .then(data => {
            console.log('Data from API:', data);
            //send confidence interval
            confidenceEstimate.textContent = `Confidence: ${data.confidence}%`;

            //send classification
            classificationLabel.textContent = `Classification: ${data.classification}`;
        })
        .catch(error => {
            console.error('Error fetching data from API:', error);
        });
}