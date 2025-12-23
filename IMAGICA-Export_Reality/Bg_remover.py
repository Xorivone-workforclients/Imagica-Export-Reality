import os
import sys
import time
from PIL import Image
import numpy as np
from pathlib import Path

# Set longer timeout for downloads
os.environ['POOCH_TIMEOUT'] = '300'  # 5 minutes timeout

try:
    from rembg import remove, new_session
    import cv2
except ImportError:
    print("Required packages not found. Please install them using:")
    print("pip install rembg[gpu] pillow opencv-python")
    print("or")
    print("pip install rembg pillow opencv-python")
    sys.exit(1)

class WeddingPhotoProcessor:
    def __init__(self, model_name='u2net'):
        """
        Initialize the photo processor with specified model
        with fallback to simpler models if preferred fails
        
        Available models:
        - 'u2net': General purpose (good for people)
        - 'u2net_human_seg': Specifically for human subjects (best for wedding photos)
        - 'silueta': Good for objects and people
        """
        self.model_name = model_name
        self.session = None
        self.initialize_session()
        
    def initialize_session(self, retries=3, delay=5):
        """
        Initialize session with retry logic
        
        Args:
            retries (int): Number of retry attempts
            delay (int): Delay between retries in seconds
        """
        models_to_try = [self.model_name, 'u2net', 'silueta']
        
        for attempt in range(retries):
            for model in models_to_try:
                try:
                    print(f"Attempt {attempt + 1}: Trying to load {model} model...")
                    self.session = new_session(model)
                    print(f"✅ Successfully loaded {model} model")
                    self.model_name = model  # Update to the model that worked
                    return
                except Exception as e:
                    print(f"⚠️ Failed to load {model} model: {str(e)}")
                    if model != models_to_try[-1]:
                        print(f"Trying next model...")
                    time.sleep(delay)
        
        print("❌ Failed to initialize any model after multiple attempts")
        print("Possible solutions:")
        print("1. Check your internet connection")
        print("2. Manually download the model files:")
        print("   - u2net: https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2net.onnx")
        print("   - u2net_human_seg: https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2net_human_seg.onnx")
        print("   Place them in ~/.u2net/ directory")
        sys.exit(1)
    
    def remove_background(self, input_path, output_path=None, output_format='PNG'):
        """
        Remove background from a single image
        
        Args:
            input_path (str): Path to input image
            output_path (str): Path for output image (optional)
            output_format (str): Output format ('PNG' or 'WEBP')
        """
        try:
            if not self.session:
                raise RuntimeError("Model session not initialized")
                
            # Read input image
            with open(input_path, 'rb') as f:
                input_data = f.read()
            
            # Remove background
            output_data = remove(input_data, session=self.session)
            
            # Generate output path if not provided
            if output_path is None:
                input_file = Path(input_path)
                output_path = input_file.parent / f"{input_file.stem}_no_bg.{output_format.lower()}"
            
            # Save the result
            with open(output_path, 'wb') as f:
                f.write(output_data)
            
            print(f"✅ Successfully processed: {input_path}")
            print(f"   Saved to: {output_path}")
            print(f"   Model used: {self.model_name}")
            
            return str(output_path)
            
        except Exception as e:
            print(f"❌ Error processing {input_path}: {str(e)}")
            return None
    
    def process_folder(self, input_folder, output_folder=None, output_format='PNG'):
        """
        Process all images in a folder
        
        Args:
            input_folder (str): Path to folder containing images
            output_folder (str): Path to output folder (optional)
            output_format (str): Output format ('PNG' or 'WEBP')
        """
        input_path = Path(input_folder)
        
        if not input_path.exists():
            print(f"❌ Input folder does not exist: {input_folder}")
            return
        
        # Create output folder if not specified
        if output_folder is None:
            output_path = input_path / "processed"
        else:
            output_path = Path(output_folder)
        
        output_path.mkdir(parents=True, exist_ok=True)
        
        # Supported image extensions
        supported_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.webp'}
        
        # Find all image files
        image_files = [
            f for f in input_path.iterdir() 
            if f.is_file() and f.suffix.lower() in supported_extensions
        ]
        
        if not image_files:
            print(f"❌ No supported image files found in {input_folder}")
            return
        
        print(f"🔍 Found {len(image_files)} images to process...")
        print(f"ℹ️ Using model: {self.model_name}")
        
        successful = 0
        failed = 0
        
        for idx, img_file in enumerate(image_files, 1):
            output_file = output_path / f"{img_file.stem}_no_bg.{output_format.lower()}"
            
            print(f"\nProcessing {idx}/{len(image_files)}: {img_file.name}")
            
            result = self.remove_background(
                str(img_file), 
                str(output_file), 
                output_format
            )
            
            if result:
                successful += 1
            else:
                failed += 1
        
        print(f"\n📊 Processing complete!")
        print(f"   ✅ Successful: {successful}")
        print(f"   ❌ Failed: {failed}")
        print(f"   📁 Output folder: {output_path}")
    
    def add_custom_background(self, no_bg_image_path, background_path, output_path):
        """
        Add a custom background to an image with removed background
        
        Args:
            no_bg_image_path (str): Path to image with transparent background
            background_path (str): Path to background image
            output_path (str): Path for final output
        """
        try:
            # Load images
            foreground = Image.open(no_bg_image_path).convert("RGBA")
            background = Image.open(background_path).convert("RGB")
            
            # Resize background to match foreground
            background = background.resize(foreground.size, Image.Resampling.LANCZOS)
            
            # Create a new image with the background
            result = Image.new("RGB", foreground.size, (255, 255, 255))
            result.paste(background, (0, 0))
            result.paste(foreground, (0, 0), foreground)
            
            # Save result
            result.save(output_path, quality=95)
            print(f"✅ Custom background applied: {output_path}")
            
        except Exception as e:
            print(f"❌ Error adding custom background: {str(e)}")

def main():
    print("🎭 Wedding Photo Background Remover")
    print("=" * 40)
    
    try:
        # Initialize processor with human segmentation model (best for wedding photos)
        processor = WeddingPhotoProcessor(model_name='u2net_human_seg')
    except Exception as e:
        print(f"❌ Fatal error: {str(e)}")
        return
    
    while True:
        print("\nChoose an option:")
        print("1. Process a single image")
        print("2. Process all images in a folder")
        print("3. Add custom background to processed image")
        print("4. Exit")
        
        choice = input("\nEnter your choice (1-4): ").strip()
        
        if choice == '1':
            input_path = input("Enter path to image file: ").strip()
            if os.path.exists(input_path):
                output_format = input("Output format (PNG/WEBP) [PNG]: ").strip().upper() or 'PNG'
                processor.remove_background(input_path, output_format=output_format)
            else:
                print("❌ File not found!")
        
        elif choice == '2':
            input_folder = input("Enter path to folder containing images: ").strip()
            if os.path.exists(input_folder):
                output_folder = input("Enter output folder path (press Enter for default): ").strip() or None
                output_format = input("Output format (PNG/WEBP) [PNG]: ").strip().upper() or 'PNG'
                processor.process_folder(input_folder, output_folder, output_format)
            else:
                print("❌ Folder not found!")
        
        elif choice == '3':
            no_bg_path = input("Enter path to image with removed background: ").strip()
            bg_path = input("Enter path to background image: ").strip()
            output_path = input("Enter output path: ").strip()
            
            if os.path.exists(no_bg_path) and os.path.exists(bg_path):
                processor.add_custom_background(no_bg_path, bg_path, output_path)
            else:
                print("❌ One or more files not found!")
        
        elif choice == '4':
            print("👋 Goodbye!")
            break
        
        else:
            print("❌ Invalid choice! Please try again.")

if __name__ == "__main__":
    main()