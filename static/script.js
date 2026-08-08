const messageInput = document.getElementById("message");
const charCount = document.getElementById("charCount");

if (messageInput && charCount) {

    function updateCharacterCount() {
        charCount.textContent = messageInput.value.length;
    }

    updateCharacterCount();

    messageInput.addEventListener(
        "input",
        updateCharacterCount
    );
}