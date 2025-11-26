document.addEventListener('DOMContentLoaded', () => {
    const uploadSection = document.getElementById('upload-section');
    const processSection = document.getElementById('process-section');
    const resultSection = document.getElementById('result-section');
    const loadingOverlay = document.getElementById('loading-overlay');
    
    const fileInput = document.getElementById('file-input');
    const uploadArea = document.querySelector('.upload-area');
    
    const filenameDisplay = document.getElementById('filename-display');
    const originalSizeDisplay = document.getElementById('original-size-display');
    const estimatedSizeDisplay = document.getElementById('estimated-size');
    
    const sizeSlider = document.getElementById('size-slider');
    const sliderValue = document.getElementById('slider-value');
    
    const processBtn = document.getElementById('process-btn');
    const cancelBtn = document.getElementById('cancel-btn');
    const resetBtn = document.getElementById('reset-btn');
    
    const newSizeDisplay = document.getElementById('new-size-display');
    const reductionDisplay = document.getElementById('reduction-display');
    const downloadLink = document.getElementById('download-link');
    
    let currentFile = null;
    let currentOriginalSize = 0;
    let currentFilename = '';

    // Drag and Drop
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        uploadArea.addEventListener(eventName, preventDefaults, false);
    });

    function preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }

    ['dragenter', 'dragover'].forEach(eventName => {
        uploadArea.addEventListener(eventName, highlight, false);
    });

    ['dragleave', 'drop'].forEach(eventName => {
        uploadArea.addEventListener(eventName, unhighlight, false);
    });

    function highlight(e) {
        uploadArea.classList.add('dragover');
    }

    function unhighlight(e) {
        uploadArea.classList.remove('dragover');
    }

    uploadArea.addEventListener('drop', handleDrop, false);

    function handleDrop(e) {
        const dt = e.dataTransfer;
        const files = dt.files;
        handleFiles(files);
    }

    fileInput.addEventListener('change', function() {
        handleFiles(this.files);
    });

    function handleFiles(files) {
        if (files.length > 0) {
            uploadFile(files[0]);
        }
    }

    function uploadFile(file) {
        const formData = new FormData();
        formData.append('file', file);

        loadingOverlay.classList.remove('hidden');

        fetch('/upload', {
            method: 'POST',
            body: formData
        })
        .then(response => response.json())
        .then(data => {
            loadingOverlay.classList.add('hidden');
            if (data.error) {
                alert(data.error);
                return;
            }
            
            currentFilename = data.filename;
            currentOriginalSize = data.original_size;
            
            filenameDisplay.textContent = file.name; // Use original name for display
            originalSizeDisplay.textContent = data.original_size_display;
            
            updateEstimatedSize();
            
            uploadSection.classList.add('hidden');
            processSection.classList.remove('hidden');
        })
        .catch(error => {
            loadingOverlay.classList.add('hidden');
            console.error('Error:', error);
            alert('An error occurred during upload.');
        });
    }

    // Slider Logic
    sizeSlider.addEventListener('input', function() {
        sliderValue.textContent = this.value + '%';
        updateEstimatedSize();
    });

    function updateEstimatedSize() {
        const percentage = parseInt(sizeSlider.value);
        const estimatedBytes = currentOriginalSize * (percentage / 100);
        estimatedSizeDisplay.textContent = formatBytes(estimatedBytes);
    }

    function formatBytes(bytes, decimals = 2) {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const dm = decimals < 0 ? 0 : decimals;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
    }

    // Process Image
    processBtn.addEventListener('click', () => {
        loadingOverlay.classList.remove('hidden');
        
        fetch('/process', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                filename: currentFilename,
                percentage: parseInt(sizeSlider.value)
            })
        })
        .then(response => response.json())
        .then(data => {
            loadingOverlay.classList.add('hidden');
            if (data.error) {
                alert(data.error);
                return;
            }
            
            newSizeDisplay.textContent = data.new_size_display;
            reductionDisplay.textContent = data.reduction_percentage;
            downloadLink.href = data.download_url;
            
            processSection.classList.add('hidden');
            resultSection.classList.remove('hidden');
        })
        .catch(error => {
            loadingOverlay.classList.add('hidden');
            console.error('Error:', error);
            alert('An error occurred during processing.');
        });
    });

    // Navigation
    cancelBtn.addEventListener('click', () => {
        processSection.classList.add('hidden');
        uploadSection.classList.remove('hidden');
        fileInput.value = '';
    });

    resetBtn.addEventListener('click', () => {
        resultSection.classList.add('hidden');
        uploadSection.classList.remove('hidden');
        fileInput.value = '';
        sizeSlider.value = 50;
        sliderValue.textContent = '50%';
    });
});
