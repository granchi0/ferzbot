"""Controllo cloud del modello di riserva e del riconoscimento del testo."""
from PIL import Image, ImageDraw, ImageFont
from src.local_vision import model_and_processor, contains_text

def main():
    import torch
    model,processor=model_and_processor()
    image=Image.new("RGB",(640,360),"white")
    font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",48)
    ImageDraw.Draw(image).text((40,120),"FERZ VIDEO TEST",font=font,fill="black")
    assert contains_text(image), "OCR non operativo"
    inputs=processor(text=["a page of printed text","a photograph of a volcano"],
                     images=[image],return_tensors="pt",padding=True)
    with torch.inference_mode():
        scores=model(**inputs).logits_per_image
    assert scores.shape==(1,2) and torch.isfinite(scores).all()
    print("Verifica visiva cloud operativa")

if __name__=="__main__":
    main()
