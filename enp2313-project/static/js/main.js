console.log("Loaded Main.js");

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
        };
        reader.readAsDataURL(file);
    });
}
