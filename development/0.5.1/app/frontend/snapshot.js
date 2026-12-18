// Manual stills never leave this browser. No camera, network or cloud API.
(() => {
  const card = document.createElement('article');
  card.innerHTML = `<h2>Private image viewer</h2>
    <p>View an existing JPEG or PNG (up to 8 MB). This is a manual import. No camera connection is made.
    Save only on a trusted browser. Other users of this browser profile can see saved images.</p>
    <label>Choose a still image<input type="file" accept="image/png,image/jpeg"></label>
    <p role="status"></p><img hidden alt="Manually imported fridge contents">
    <button disabled>Save to this browser</button> <button disabled>Remove saved image</button>`;
  document.getElementById('fridgecam').append(card);
  const picker = card.querySelector('input');
  const picture = card.querySelector('img');
  const [save, remove] = card.querySelectorAll('button');
  const note = card.querySelector('[role=status]');
  let db, current;
  function show(value, saved) {
    if (picture.src) URL.revokeObjectURL(picture.src);
    picture.hidden = !value;
    if (value) picture.src = URL.createObjectURL(value.blob);
    else picture.removeAttribute('src');
    current = value;
    note.textContent = value ? `${saved?'Saved locally':'Preview only'} · Imported ${new Date(value.time).toLocaleString()}. Capture time unknown.` : 'No saved image.';
    save.disabled = !db || !value || saved;
  }
  function unavailable() {
    note.textContent = 'Browser storage unavailable. Any existing saved image may remain.';
    picker.disabled = false;
  }
  picker.disabled = true;
  try {
    const open = indexedDB.open('kitchen-stills',1);
    open.onupgradeneeded = () => open.result.createObjectStore('images');
    open.onerror = unavailable;
    open.onsuccess = () => {
      db = open.result;
      const read = db.transaction('images').objectStore('images').get('latest');
      read.onerror = unavailable;
      read.onsuccess = () => {
        show(read.result,true);
        remove.disabled = !current;
        picker.disabled = false;
      };
    };
  } catch { unavailable(); }
  picker.onchange = async () => {
    const file = picker.files[0];
    if (!file) return;
    picker.value = '';
    picker.disabled = save.disabled = remove.disabled = true;
    try {
      if (!['image/jpeg','image/png'].includes(file.type) || file.size > 8_000_000) throw Error();
      const bitmap = await createImageBitmap(file);
      try {
        const scale = Math.min(1,1920/Math.max(bitmap.width,bitmap.height));
        const canvas = document.createElement('canvas');
        canvas.width = Math.max(1,Math.round(bitmap.width*scale));
        canvas.height = Math.max(1,Math.round(bitmap.height*scale));
        canvas.getContext('2d').drawImage(bitmap,0,0,canvas.width,canvas.height);
        const blob = await new Promise(resolve=>canvas.toBlob(resolve,'image/jpeg',.9));
        if (!blob) throw Error();
        show({blob,time:Date.now()},false);
      } finally { bitmap.close(); }
    } catch { note.textContent = 'Choose a valid JPEG or PNG up to 8 MB.'; }
    finally { picker.disabled = false; remove.disabled = !db; }
  };
  function store(value) {
    picker.disabled = save.disabled = remove.disabled = true;
    try {
      const tx = db.transaction('images','readwrite');
      const images = tx.objectStore('images');
      if (value) images.put(value,'latest');
      else images.delete('latest');
      tx.oncomplete = () => {
        show(value,true);
        picker.disabled = false;
        remove.disabled = !value;
      };
      tx.onabort = unavailable;
    } catch { unavailable(); }
  }
  save.onclick = () => {
    if (confirm('Save this image on this browser and replace any previous saved image?')) store(current);
  };
  remove.onclick = () => {
    if (confirm('Remove the saved image and clear the preview?')) store(null);
  };
})();
