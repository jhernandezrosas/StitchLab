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

const dimensionError = document.getElementById("dimensionError");
const minDimension = 1;
const maxDimension = 300;

function isValidDimension(dimension){
    return Number.isFinite(dimension) &&
        dimension >= minDimension &&
        dimension <= maxDimension;
}

function updateImageSize(changedDimension) {
    if (!editorImage.naturalWidth) {
        return;
    }
    let widthMM = Number(widthInput.value);
    let heightMM = Number(heightInput.value);

    if (lockAspectRatio.checked) {
        if (changedDimension === "width") {
            heightMM = widthMM / aspectRatio;

        } else if (changedDimension === "height") {
            widthMM = heightMM * aspectRatio;
        }
    }
    if (
        !isValidDimension(widthMM) ||
        !isValidDimension(heightMM)
    ) {
        dimensionError.textContent =
            "Design dimensions must be between 1 and 300 mm.";

        dimensionError.removeAttribute("hidden");
        return;
    }

    dimensionError.setAttribute("hidden", "");

    // Update the input fields with valid dimensions.
    widthInput.value = widthMM.toFixed(1);
    heightInput.value = heightMM.toFixed(1);

    editorImage.style.width =
        (widthMM * pixelsPerMM) + "px";

    editorImage.style.height =
        (heightMM * pixelsPerMM) + "px";

    console.log(
        "Design size:",
        widthMM,
        "x",
        heightMM,
        "mm"
    );
}
if (savedImage) {

    editorImage.onload = function () {

        aspectRatio =
            editorImage.naturalWidth / editorImage.naturalHeight;

        const initialWidth = aspectRatio >= 1 ? 100 : 100 * aspectRatio;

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