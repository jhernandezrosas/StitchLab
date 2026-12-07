
const editorImage = document.getElementById("editorImage");
const editorMessage = document.getElementById("editorMessage");

const widthInput = document.getElementById("designWidth");
const heightInput = document.getElementById("designHeight");

const lockAspectRatio = document.getElementById("lockAspectRatio");

const savedImage = sessionStorage.getItem("stitchlabImage");

let aspectRatio = 1;

const pixelsPerMM = 96 / 25.4;

const dimensionError = document.getElementById("dimensionError");

const minDimension = 1;
const maxDimension = 300;

const convertDesign = document.getElementById("convertDesign");
const processingMessage = document.getElementById("processingMessage");

const removeBackground = document.getElementById("removeBackground");

const originalView = document.getElementById("originalView");
const processedView = document.getElementById("processedView");

let processedImageData = null;
let isProcessing = false;

convertDesign.disabled = true;
processedView.disabled = true;


function isValidDimension(dimension) {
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

        convertDesign.disabled = true;

        return;
    }

    dimensionError.setAttribute("hidden", "");

    convertDesign.disabled = isProcessing;

    widthInput.value = widthMM.toFixed(1);
    heightInput.value = heightMM.toFixed(1);

    editorImage.style.width =
        (Number(widthInput.value) * pixelsPerMM) + "px";

    editorImage.style.height =
        (Number(heightInput.value) * pixelsPerMM) + "px";

    console.log(
        "Design size:",
        widthInput.value,
        "x",
        heightInput.value,
        "mm"
    );
}


if (savedImage) {

    editorImage.onload = function () {

        aspectRatio =
            editorImage.naturalWidth / editorImage.naturalHeight;

        const initialWidth =
            aspectRatio >= 1 ? 100 : 100 * aspectRatio;

        const initialHeight =
            initialWidth / aspectRatio;

        widthInput.value = initialWidth;
        heightInput.value = initialHeight.toFixed(1);

        editorImage.removeAttribute("hidden");

        editorMessage.hidden = true;

        updateImageSize("width");
    };

    editorImage.src = savedImage;
}


function switchPreview(view) {

    const processedPreview =
        document.getElementById("processedPreview");

    if (view === "processed" && processedPreview) {

        editorImage.hidden = true;
        processedPreview.hidden = false;

        originalView.classList.remove("active");
        processedView.classList.add("active");

    } else {

        editorImage.hidden = !savedImage;

        if (processedPreview) {
            processedPreview.hidden = true;
        }

        originalView.classList.add("active");
        processedView.classList.remove("active");
    }
}


function invalidateProcessedPreview() {

    processedImageData = null;

    switchPreview("original");

    processedView.disabled = true;

    const processedPreview =
        document.getElementById("processedPreview");

    if (processedPreview) {
        processedPreview.remove();
    }

    processingMessage.hidden = true;
}


async function processImage() {

    if (isProcessing || !savedImage || !editorImage.naturalWidth) {
        return;
    }

    if (
        !isValidDimension(Number(widthInput.value)) ||
        !isValidDimension(Number(heightInput.value))
    ) {
        return;
    }

    if (convertDesign.disabled) {
        return;
    }

    const designData = {
        image: savedImage,
        width: Number(widthInput.value),
        height: Number(heightInput.value),
        removeBackground: removeBackground.checked
    };

    invalidateProcessedPreview();

    isProcessing = true;

    processingMessage.hidden = false;
    processingMessage.textContent = "Processing image...";

    convertDesign.disabled = true;

    widthInput.disabled = true;
    heightInput.disabled = true;
    lockAspectRatio.disabled = true;
    removeBackground.disabled = true;

    try {

        const response = await fetch("/api/process-image", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify(designData)
        });

        const result = await response.json();

        if (!response.ok || !result.success) {
            throw new Error(
                result.message || "Processing failed."
            );
        }

        if (!result.processedImage) {
            throw new Error("No processed image was returned.");
        }

        processingMessage.textContent =
            result.message +
            " Colors: " + result.colorCount +
            " | Contours: " + result.contourCount;

        processedImageData = result.processedImage;

        const existingPreview =
            document.getElementById("processedPreview");

        if (existingPreview) {
            existingPreview.remove();
        }

        const processedPreview =
            document.createElement("img");

        processedPreview.id = "processedPreview";
        processedPreview.src = processedImageData;
        processedPreview.alt = "Processed embroidery design";

        processedPreview.style.width =
            (result.width * pixelsPerMM) + "px";

        processedPreview.style.height =
            (result.height * pixelsPerMM) + "px";

        editorImage.insertAdjacentElement(
            "afterend",
            processedPreview
        );

        processedView.disabled = false;

        switchPreview("processed");

        console.log("Backend response:", result);

    } catch (error) {

        processingMessage.hidden = false;

        processingMessage.textContent =
            "Error: " + error.message;

        console.error("Processing error:", error);

    } finally {

        isProcessing = false;

        widthInput.disabled = false;
        heightInput.disabled = false;
        lockAspectRatio.disabled = false;
        removeBackground.disabled = false;

        convertDesign.disabled =
            !isValidDimension(Number(widthInput.value)) ||
            !isValidDimension(Number(heightInput.value));
    }
}


widthInput.addEventListener("change", function () {

    updateImageSize("width");

    invalidateProcessedPreview();
});


heightInput.addEventListener("change", function () {

    updateImageSize("height");

    invalidateProcessedPreview();
});


widthInput.addEventListener("input", function () {

    invalidateProcessedPreview();

    convertDesign.disabled = true;
});


heightInput.addEventListener("input", function () {

    invalidateProcessedPreview();

    convertDesign.disabled = true;
});


lockAspectRatio.addEventListener("change", function () {

    updateImageSize("width");

    invalidateProcessedPreview();
});


removeBackground.addEventListener(
    "change",
    invalidateProcessedPreview
);


originalView.addEventListener("click", function () {

    switchPreview("original");
});


processedView.addEventListener("click", function () {

    switchPreview("processed");
});


convertDesign.addEventListener("click", processImage);
