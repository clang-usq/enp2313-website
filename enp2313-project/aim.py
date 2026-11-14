#How to load a saved PyTorch model, reference:
#https://docs.pytorch.org/tutorials/beginner/saving_loading_models.html
#Pillow PIL reference: https://pillow.readthedocs.io/en/stable/reference/Image.html#PIL.Image.open

from pathlib import Path
from io import BytesIO
import torch
from PIL import Image, ImageOps
from torchvision.models import resnet50, ResNet50_Weights


#locate the saved model relative to this Python file
BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "models" / "equipment_classifier_resnet50_20epochs_lr0.0001_batch4.pth"

#read the saved checkpoint and load its tensors onto the CPU
checkpoint = torch.load(MODEL_PATH, map_location="cpu", weights_only=True,)

#keep the class names in their saved prediction order
class_names = checkpoint["classes"]

#build the ResNet50 model with one output per equipment class
model = resnet50(weights=None)
model.fc = torch.nn.Linear(model.fc.in_features, len(class_names))

#apply the saved trained weights
model.load_state_dict(checkpoint["model_state_dict"], strict=True)

#set the model to evaluation mode for predictions
model.eval()

#ResNet18 image preprocessing reference:
#https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.resnet18.html

#ResNet50 image preprocessing reference:
#https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.resnet50.html


#Resize the shorter side to 232 pixels, centre crop to 224, then normalise
preprocess = ResNet50_Weights.IMAGENET1K_V2.transforms()

def classify_image(contents):
    if not contents:
        raise ValueError("No image data supplied")

    #open the image, correct its orientation and convert it to RGB
    with Image.open(BytesIO(contents)) as uploaded_image:
        image = ImageOps.exif_transpose(uploaded_image).convert("RGB")
        image_tensor = preprocess(image).unsqueeze(0)

    #run the trained model to obtain class scores
    with torch.inference_mode():
        outputs = model(image_tensor)
        probabilities = torch.softmax(outputs, dim=1)[0]

    #select the class with the highest score
    confidence, class_index = probabilities.max(dim=0)
    
    return {"classification": class_names[class_index.item()], "confidence": confidence.item()}

#practice test an image with the trained model
if __name__ == "__main__":
    print(f"Loaded model: {MODEL_PATH.name}")

    image_path = Path(input("Paste the full path to an image: ").strip().strip('"'))

    if not image_path.is_file():
        raise ValueError("Enter the full path to an image file, including its filename")

    result = classify_image(image_path.read_bytes())

    print(f"Classification: {result['classification']}")
    print(f"Confidence: {result['confidence'] * 100:.1f}%")
