//finding the image in the html file
const editorImage = document.getElementById("editorImage");

//finding message when no image is uploaded
const editorMessage = document.getElementById("editorMessage");

//width and height input fields
const widthInput = document.getElementById("designWidth");
const heightInput = document.getElementById("designHeight");

//aspect ratio checkbox
const lockAspectRatio = document.getElementById("lockAspectRatio");

//getting image saved at the start
const savedImage = sessionStorage.getItem("stitchlabImage");

// storing the original width-to-height ratio
let aspectRatio = 1;

// approx number of CSS pixels per mm
const pixelsPerMM = 96 / 25.4;

function updateImageSize(changedDimension) {

    // reading the width and height entered by the user
    let widthMM = Number(widthInput.value);
    let heightMM = Number(heightInput.value);

    // checking if either dimension is invalid - stop
    if (
        !Number.isFinite(widthMM) ||
        !Number.isFinite(heightMM) ||
        widthMM <= 0 ||
        heightMM <= 0 ||
        widthMM > 300 ||
        heightMM > 300
    ) {
        return;
    }

    if (lockAspectRatio.checked) {

        if (changedDimension === "width") {

            heightMM = widthMM / aspectRatio;

            heightInput.value = heightMM.toFixed(1);

        } else if (changedDimension === "height") {

            widthMM = heightMM * aspectRatio;

            widthInput.value = widthMM.toFixed(1);
        }
    }

    editorImage.style.width =
        (widthMM * pixelsPerMM) + "px";

    editorImage.style.height =
        (heightMM * pixelsPerMM) + "px";

    console.log("Design size:", widthMM, "x", heightMM, "mm");
}


if (savedImage) {

    editorImage.onload = function () {

        aspectRatio =
            editorImage.naturalWidth / editorImage.naturalHeight;

        const initialWidth = 100;

        const initialHeight = initialWidth / aspectRatio;

        widthInput.value = initialWidth;
        heightInput.value = initialHeight.toFixed(1);

        editorImage.removeAttribute("hidden");

        editorMessage.hidden = true;

        updateImageSize("width");
    };

    editorImage.src = savedImage;
}



widthInput.addEventListener("change", function () {
    updateImageSize("width");
});

heightInput.addEventListener("change", function () {
    updateImageSize("height");
});

lockAspectRatio.addEventListener("change", function () {
    if (lockAspectRatio.checked) {
        updateImageSize("width");
    }
});