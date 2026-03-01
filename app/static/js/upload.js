// Получаем элементы
let dropArea = document.getElementById('drop-area');
let fileElem = document.getElementById('fileElem');
let preview = document.getElementById('preview');
let uploadBtn = document.getElementById('uploadBtn');
let progressDiv = document.getElementById('progress');

let selectedFiles = [];

// Предотвращаем стандартное поведение при перетаскивании
['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
    dropArea.addEventListener(eventName, preventDefaults, false);
    document.body.addEventListener(eventName, preventDefaults, false);
});

function preventDefaults(e) {
    e.preventDefault();
    e.stopPropagation();
}

// Подсветка при перетаскивании
['dragenter', 'dragover'].forEach(eventName => {
    dropArea.addEventListener(eventName, highlight, false);
});
['dragleave', 'drop'].forEach(eventName => {
    dropArea.addEventListener(eventName, unhighlight, false);
});

function highlight() {
    dropArea.classList.add('highlight');
}
function unhighlight() {
    dropArea.classList.remove('highlight');
}

// Обработка выбранных файлов
dropArea.addEventListener('drop', handleDrop, false);
fileElem.addEventListener('change', function(e) {
    handleFiles(this.files);
});

function handleDrop(e) {
    let dt = e.dataTransfer;
    let files = dt.files;
    handleFiles(files);
}

function handleFiles(files) {
    selectedFiles = [...files];
    preview.innerHTML = '';
    uploadBtn.style.display = 'block';
    for (let file of selectedFiles) {
        let reader = new FileReader();
        reader.onload = function(e) {
            let img = document.createElement('img');
            img.src = e.target.result;
            img.className = 'preview-img';
            preview.appendChild(img);
        }
        reader.readAsDataURL(file);
    }
}

// Загрузка файлов
uploadBtn.addEventListener('click', function() {
    let formData = new FormData();
    for (let file of selectedFiles) {
        formData.append('photos[]', file);
    }

    fetch('/upload', {
        method: 'POST',
        body: formData
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            progressDiv.innerHTML = '<p style="color:green;">Загружено успешно!</p>';
            setTimeout(() => window.location.href = '/gallery', 1500);
        } else {
            progressDiv.innerHTML = '<p style="color:red;">Ошибка: ' + data.error + '</p>';
        }
    })
    .catch(error => {
        progressDiv.innerHTML = '<p style="color:red;">Ошибка соединения</p>';
    });
});