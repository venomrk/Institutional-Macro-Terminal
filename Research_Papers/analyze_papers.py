
import os
import shutil
import glob
import re
try:
    import pypdf
except ImportError:
    pypdf = None

source_dir = r"C:\Users\raksh\Downloads\fto based papers"
dest_fto = r"C:\Users\raksh\Desktop\FTO_Papers"
dest_holarc = r"C:\Users\raksh\Desktop\Holarc_SPD"

files = glob.glob(os.path.join(source_dir, "*"))

print(f"Scanning {len(files)} files...")

fto_count = 0
holarc_count = 0
spd_count = 0

for file_path in files:
    filename = os.path.basename(file_path).lower()
    
    # Check filename first
    is_fto = "fto" in filename
    is_holarc = "holarc" in filename
    is_spd = "spd" in filename or "spray" in filename
    
    content_text = ""
    # If not clear from filename, try to read PDF
    if (not is_fto and not is_holarc and not is_spd) and file_path.endswith(".pdf") and pypdf:
        try:
            reader = pypdf.PdfReader(file_path)
            if len(reader.pages) > 0:
                content_text = reader.pages[0].extract_text().lower()
                if "fto" in content_text: is_fto = True
                if "holarc" in content_text: is_holarc = True
                if "spd" in content_text or "spray pyrolysis" in content_text: is_spd = True
        except Exception as e:
            # print(f"Error reading {filename}: {e}")
            pass

    if is_holarc:
        print(f"FOUND HOLARC: {filename}")
        holarc_count += 1
    
    if is_spd:
        spd_count += 1
        
    if is_fto:
        fto_count += 1

print(f"Summary:")
print(f"FTO matches: {fto_count}")
print(f"Holarc matches: {holarc_count}")
print(f"SPD matches: {spd_count}")

