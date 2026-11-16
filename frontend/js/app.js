//file input for users to select image - searching HTML for ID element
const imageUpload =
    document.getElementById("imageUpload")

const preview =
    document.getElementById("imagePreview");
console.log("Image preview element:", preview)


if(imageUpload && preview) {
    //runs when user selects a file
    imageUpload.addEventListener("change", function() {
        //gets first file that was selected
        const file = this.files[0];
        console.log("Selected file:", file);
        //stops function if no file was selected
        if (!file)
            return;
        //checks if file is right type
        if (!["image/png", "image/jpeg"].includes(file.type)) {
            alert("Please select a PNG or JPG image");
            this.value = "";
            return;
        }

        const reader = new FileReader();
        reader.onload = function (event) {
            preview.src = event.target.result;
            preview.removeAttribute("hidden");

            const startButton =
                document.getElementById("startDesigning");
            startButton.removeAttribute("hidden");

            console.log("preview hidden:", preview.hidden)
            //preview.hiden = false;
        };
        reader.readAsDataURL(file)
    });
}

/* opening StitchLab editor.html - finding the image and temp save in browser */

const startButton = document.getElementById("startDesigning");

if(startButton){
    startButton.addEventListener("click", function() {

        const preview = document.getElementById("imagePreview");

        if(!preview || preview.hidden || !preview.src) {
            alert("Please Upload an Image");
            return;
        }

        sessionStorage.setItem("stitchlabImage", preview.src);
        console.log(
            "Image saved:",
            sessionStorage.getItem("stitchlabImage") !== null
        );

        window.location.href = "editor.html";

    });
}
