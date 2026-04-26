import requests
import torch
import numpy as np
from PIL import Image
import io

class MaplestoryCharacterNode:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "api_key": ("STRING", {"default": ""}),
                "character_name": ("STRING", {"default": ""}),
                "action": (["A00", "A01", "A02", "A03", "A04", "A05", "A06", "A07", "A08", "A09", "A10", "A11", "A12", "A13", "A14", "A15", "A16", "A17", "A18", "A19", "A20", "A21", "A22", "A23", "A24", "A25", "A26", "A27", "A28", "A29", "A30", "A31", "A32", "A33", "A34", "A35", "A36", "A37", "A38", "A39", "A40", "A41"], {"default": "A00"}),
                "action_frame": ("INT", {"default": 0, "min": 0, "max": 10}),
                "emotion": (["E00", "E01", "E02", "E03", "E04", "E05", "E06", "E07", "E08", "E09", "E10", "E11", "E12", "E13", "E14", "E15", "E16", "E17", "E18", "E19", "E20", "E21", "E22", "E23", "E24"], {"default": "E00"}),
                "emotion_frame": ("INT", {"default": 0, "min": 0, "max": 10}),
                "wmotion": (["W00", "W01", "W02", "W03", "W04"], {"default": "W00"}),
                "flip_horizontal": (["disabled", "enabled"], {"default": "disabled"}),
                "background_color": (["transparent", "white", "black", "gray", "pastel_pink", "pastel_blue", "pastel_green", "pastel_yellow", "pastel_purple"], {"default": "transparent"}),
            },
            "optional": {
                "date (optional)": ("STRING", {"default": ""}),
            }
        }

    RETURN_TYPES = ("STRING", "STRING", "INT", "STRING", "IMAGE", "MASK")
    RETURN_NAMES = ("character_name", "world_name", "character_level", "character_guild_name", "character_image", "mask")
    FUNCTION = "get_character_info"
    CATEGORY = "Maplestory"

    def get_character_info(self, api_key, character_name, action, action_frame, emotion, emotion_frame, wmotion, flip_horizontal, background_color, **kwargs):
        date = kwargs.get("date (optional)", "")
        headers = {
            "x-nxopen-api-key": api_key,
            "accept": "application/json"
        }

        # Color mapping
        colors = {
            "white": (255, 255, 255),
            "black": (0, 0, 0),
            "gray": (128, 128, 128),
            "pastel_pink": (255, 209, 220),
            "pastel_blue": (173, 216, 230),
            "pastel_green": (152, 251, 152),
            "pastel_yellow": (255, 255, 224),
            "pastel_purple": (221, 160, 221)
        }

        # 1. Get OCID
        id_url = f"https://open.api.nexon.com/maplestory/v1/id?character_name={character_name}"
        try:
            response = requests.get(id_url, headers=headers)
            response.raise_for_status()
            ocid = response.json().get("ocid")
        except requests.exceptions.RequestException as e:
            error_msg = response.text if 'response' in locals() else str(e)
            raise Exception(f"Failed to get OCID: {error_msg}")

        # 2. Get Basic Info
        basic_url = f"https://open.api.nexon.com/maplestory/v1/character/basic?ocid={ocid}"
        if date and date.strip():
            basic_url += f"&date={date.strip()}"
        
        try:
            response = requests.get(basic_url, headers=headers)
            response.raise_for_status()
            data = response.json()
        except requests.exceptions.RequestException as e:
            error_msg = response.text if 'response' in locals() else str(e)
            raise Exception(f"Failed to get basic info: {error_msg}")
        
        # 3. Construct Image URL with query parameters
        base_image_url = data.get("character_image")
        if base_image_url:
            if "?" in base_image_url:
                base_url = base_image_url.split("?")[0]
            else:
                base_url = base_image_url
            
            final_action = f"{action}.{action_frame}" if action_frame > 0 else action
            final_emotion = f"{emotion}.{emotion_frame}" if emotion_frame > 0 else emotion
            final_image_url = f"{base_url}?action={final_action}&emotion={final_emotion}&wmotion={wmotion}"
            
            # 4. Download and Process Image
            try:
                img_response = requests.get(final_image_url)
                img_response.raise_for_status()
                img = Image.open(io.BytesIO(img_response.content)).convert("RGBA")
                
                # Apply Flip
                if flip_horizontal == "enabled":
                    img = img.transpose(Image.FLIP_LEFT_RIGHT)
                
                # Extract Mask
                alpha = img.split()[-1]
                mask = np.array(alpha).astype(np.float32) / 255.0

                # Apply Background Color
                if background_color != "transparent":
                    bg_color = colors.get(background_color, (255, 255, 255))
                    bg_img = Image.new("RGB", img.size, bg_color)
                    bg_img.paste(img, (0, 0), img)
                    rgb_img = bg_img
                else:
                    rgb_img = img.convert("RGB")

                img_np = np.array(rgb_img).astype(np.float32) / 255.0
                img_tensor = torch.from_numpy(img_np)[None,]
                mask_tensor = torch.from_numpy(mask)[None,]
            except Exception as e:
                print(f"Error processing image: {e}")
                img_tensor = torch.zeros((1, 64, 64, 3))
                mask_tensor = torch.zeros((1, 64, 64))
        else:
            img_tensor = torch.zeros((1, 64, 64, 3))
            mask_tensor = torch.zeros((1, 64, 64))

        return (
            data.get("character_name", ""),
            data.get("world_name", ""),
            data.get("character_level", 0),
            data.get("character_guild_name", ""),
            img_tensor,
            mask_tensor
        )

NODE_CLASS_MAPPINGS = {
    "MaplestoryCharacterNode": MaplestoryCharacterNode
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "MaplestoryCharacterNode": "Maplestory Character Loader v1.0.3"
}
