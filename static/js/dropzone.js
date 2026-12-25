const dropZone = document.getElementById("drop-zone");
const importFileInput = document.getElementById("import-file");

if (dropZone && importFileInput) {
  const prevent = (event) => {
    event.preventDefault();
    event.stopPropagation();
  };

  for (const name of ["dragenter", "dragover"]) {
    dropZone.addEventListener(name, (event) => {
      prevent(event);
      dropZone.classList.add("drag-over");
    });
  }

  for (const name of ["dragleave", "drop"]) {
    dropZone.addEventListener(name, (event) => {
      prevent(event);
      dropZone.classList.remove("drag-over");
    });
  }

  dropZone.addEventListener("drop", (event) => {
    const files = event.dataTransfer && event.dataTransfer.files;
    if (!files || files.length === 0) {
      return;
    }
    const dt = new DataTransfer();
    dt.items.add(files[0]);
    importFileInput.files = dt.files;
    importFileInput.dispatchEvent(new Event("change", { bubbles: true }));
  });
}
