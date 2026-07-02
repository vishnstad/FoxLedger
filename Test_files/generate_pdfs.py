import os
import subprocess
import sys

try:
    import reportlab
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "reportlab"])

from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter

files_to_convert = [
    "clean_invoice.txt",
    "payment_changed_invoice.txt",
    "over_threshold_invoice.txt",
    "invalid_gstin_invoice.txt"
]

base_dir = r"d:\Documents\College_purpose\Hackathon\Fox\Test_files"

for filename in files_to_convert:
    txt_path = os.path.join(base_dir, filename)
    pdf_path = os.path.join(base_dir, filename.replace(".txt", ".pdf"))
    
    if os.path.exists(txt_path):
        with open(txt_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            
        c = canvas.Canvas(pdf_path, pagesize=letter)
        width, height = letter
        c.setFont("Courier-Bold", 14)
        
        y = height - 50
        c.drawString(50, y, f"Invoice: {filename.replace('.txt', '')}")
        y -= 30
        
        c.setFont("Courier", 10)
        for line in lines:
            line = line.replace('\n', '').replace('\r', '')
            c.drawString(50, y, line[:90]) # Slice very long lines
            y -= 14
            
            if y < 50:
                c.showPage()
                c.setFont("Courier", 10)
                y = height - 50
                
        c.save()
        print(f"Generated: {pdf_path}")
    else:
        print(f"File not found: {txt_path}")
