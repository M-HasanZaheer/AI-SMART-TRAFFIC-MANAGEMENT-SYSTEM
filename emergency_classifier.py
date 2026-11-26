
import torch
import torch.nn as nn

import cv2

from PIL import Image
from torchvision import transforms, models


class EmergencyClassifier:

    def __init__(self):

        self.device = torch.device(
            "cuda" if torch.cuda.is_available() else "cpu"
        )

        self.model_path = "models/emergency_classifier.pth"

        torch.set_num_threads(2)

        try:
            checkpoint = torch.load(
                self.model_path,
                map_location=self.device,
                weights_only=True
            )
        except TypeError:
            checkpoint = torch.load(
                self.model_path,
                map_location=self.device
            )

        raw_classes = checkpoint["classes"]

        if isinstance(raw_classes, dict):

            self.classes = [
                name for name, index in sorted(
                    raw_classes.items(),
                    key=lambda item: item[1]
                )
            ]

        else:

            self.classes = list(raw_classes)

        self.image_size = checkpoint.get(
            "image_size",
            160
        )

        self.model = models.mobilenet_v3_small(
            weights=None
        )

        input_features = self.model.classifier[3].in_features

        self.model.classifier[3] = nn.Linear(
            input_features,
            len(self.classes)
        )

        self.model.load_state_dict(
            checkpoint["model_state_dict"]
        )

        self.model.to(self.device)

        self.model.eval()

        self.transform = transforms.Compose([
            transforms.Resize(
                (self.image_size, self.image_size)
            ),

            transforms.ToTensor(),

            transforms.Normalize(
                [0.485, 0.456, 0.406],
                [0.229, 0.224, 0.225]
            )
        ])

        print("Emergency Classifier Loaded")
        print("Classes:", self.classes)
        print("Device:", self.device)

    def classify(self, vehicle_crop):

        if vehicle_crop is None or vehicle_crop.size == 0:
            return "Uncertain", 0.0

        rgb = cv2.cvtColor(
            vehicle_crop,
            cv2.COLOR_BGR2RGB
        )

        image = Image.fromarray(rgb)

        tensor = self.transform(
            image
        ).unsqueeze(0)

        tensor = tensor.to(self.device)

        with torch.inference_mode():

            output = self.model(tensor)

            probabilities = torch.softmax(
                output,
                dim=1
            )

            confidence, prediction = torch.max(
                probabilities,
                dim=1
            )

        predicted_class = self.classes[
            prediction.item()
        ]

        confidence = confidence.item()

        return predicted_class, confidence
