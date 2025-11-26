import os
import uuid
from flask import Flask, render_template, request, jsonify, send_from_directory, url_for
from PIL import Image
import pillow_heif

# Register HEIC opener
pillow_heif.register_heif_opener()

app = Flask(__name__)

UPLOAD_FOLDER = 'uploads'
PROCESSED_FOLDER = 'processed'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(PROCESSED_FOLDER, exist_ok=True)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['PROCESSED_FOLDER'] = PROCESSED_FOLDER

def get_file_size(filepath):
    return os.path.getsize(filepath)

def compress_image(input_path, output_path, target_size_bytes):
    """
    Attempts to compress the image to be under target_size_bytes.
    This is a best-effort approach using quality reduction and optimization.
    """
    img = Image.open(input_path)
    original_format = img.format
    
    # Handle HEIC/HEIF by converting to JPEG for processed output if requested, 
    # but user wants to keep format if possible. 
    # However, saving as HEIC is slow and complex. 
    # For web compatibility and ease, we often convert HEIC to JPEG.
    # But let's try to respect the original format if Pillow supports saving it.
    # Pillow-heif supports saving.
    
    save_format = original_format
    if not save_format:
        # Fallback based on extension
        ext = os.path.splitext(input_path)[1].lower()
        if ext in ['.jpg', '.jpeg']: save_format = 'JPEG'
        elif ext == '.png': save_format = 'PNG'
        elif ext == '.heic': save_format = 'HEIF'
        elif ext == '.webp': save_format = 'WEBP'
        else: save_format = 'JPEG' # Default

    # For HEIC, we might want to convert to JPEG for better compatibility if the user is okay with it,
    # but strictly they asked to reduce size. 
    # Let's stick to the format if possible, or JPEG if not.
    # Note: Saving HEIC requires pillow-heif.
    
    # Iterative compression
    min_quality = 10
    max_quality = 95
    current_quality = 85
    
    # For PNG, we can't easily adjust "quality" in the same way as JPEG.
    # We can use quantize (reduce colors).
    
    if save_format == 'PNG':
        # PNG optimization strategy: Reduce colors
        # Start with full color, then reduce if needed
        img.save(output_path, format='PNG', optimize=True)
        if os.path.getsize(output_path) <= target_size_bytes:
            return True
            
        # If still too big, quantize
        colors = 256
        while colors >= 16:
            img_quantized = img.quantize(colors=colors)
            img_quantized.save(output_path, format='PNG', optimize=True)
            if os.path.getsize(output_path) <= target_size_bytes:
                return True
            colors //= 2
        return False # Could not compress enough
        
    else:
        # JPEG, WEBP, HEIF strategy: Adjust quality
        # Binary search for quality could be faster, but linear down is safer for hitting target
        
        # First try with optimize=True
        img.save(output_path, format=save_format, optimize=True, quality=current_quality)
        if os.path.getsize(output_path) <= target_size_bytes:
            return True
            
        while current_quality > min_quality:
            current_quality -= 5
            img.save(output_path, format=save_format, optimize=True, quality=current_quality)
            if os.path.getsize(output_path) <= target_size_bytes:
                return True
                
        return False # Could not compress enough

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
        
    if file:
        filename = str(uuid.uuid4()) + "_" + file.filename
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        size = get_file_size(filepath)
        return jsonify({
            'filename': filename,
            'original_size': size,
            'original_size_display': f"{size / 1024:.2f} KB"
        })

@app.route('/process', methods=['POST'])
def process_file():
    data = request.json
    filename = data.get('filename')
    percentage = int(data.get('percentage', 50))
    
    if not filename:
        return jsonify({'error': 'Filename required'}), 400
        
    input_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if not os.path.exists(input_path):
        return jsonify({'error': 'File not found'}), 404
        
    original_size = get_file_size(input_path)
    target_size = int(original_size * (percentage / 100))
    
    output_filename = f"compressed_{filename}"
    output_path = os.path.join(app.config['PROCESSED_FOLDER'], output_filename)
    
    success = compress_image(input_path, output_path, target_size)
    
    new_size = get_file_size(output_path)
    
    return jsonify({
        'success': success,
        'new_filename': output_filename,
        'new_size': new_size,
        'new_size_display': f"{new_size / 1024:.2f} KB",
        'reduction_percentage': f"{(1 - new_size/original_size)*100:.1f}%",
        'download_url': url_for('download_file', filename=output_filename)
    })

@app.route('/download/<filename>')
def download_file(filename):
    return send_from_directory(app.config['PROCESSED_FOLDER'], filename, as_attachment=True)

if __name__ == '__main__':
    app.run(debug=True, port=5000)
