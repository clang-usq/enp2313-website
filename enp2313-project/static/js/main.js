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
    imageInput.addEventListener('change', async (event) => {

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

        const imageData = new FormData();
        imageData.append("image", file);

        try {
            const response = await fetch('/upload', {
                method : 'POST',
                body : imageData
            });

            if (!response.ok) {
                throw new Error(`Upload Failed: ${response.status}`);
            }
            const data = await response.json();
            console.log("Response from API:", data);
        }
        catch(error) {
            console.log("Could not upload image", error);
        }

    });
}
