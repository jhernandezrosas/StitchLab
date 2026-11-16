//finding the image in the html file
const editorImage = document.getElementById("editorImage");

//finding message when no image is uploaded
const editorMessage = document.getElementById("editorMessage");

//getting image saved at the start
const savedImage = sessionStorage.getItem("stitchlabImage");

//checking if image was uploaded and saved
if(savedImage && editorImage) {
    editorImage.src = savedImage;
    editorImage.removeAttribute("hidden");
    editorMessage.hidden = true;
}