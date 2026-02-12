
import os
import shutil
import glob
try:
    import pypdf
except ImportError:
    pypdf = None

source_dir = r"C:\Users\raksh\Downloads\fto based papers"
dest_fto = r"C:\Users\raksh\Desktop\FTO_Papers"
dest_holarc = r"C:\Users\raksh\Desktop\Holarc_SPD"

if not os.path.exists(dest_fto): os.makedirs(dest_fto)
if not os.path.exists(dest_holarc): os.makedirs(dest_holarc)

files = glob.glob(os.path.join(source_dir, "*"))

print(f"Sorting {len(files)} files...")

moved_spd = 0
moved_fto = 0
skipped = 0

for file_path in files:
    filename = os.path.basename(file_path)
    lower_name = filename.lower()
    
    # Check text content if PDF (and not obvious from title)
    # Optimization: Check filename first.
    
    is_spd = "spd" in lower_name or "spray" in lower_name or "pyrolysis" in lower_name
    
    # If not in filename, check content
    if not is_spd and file_path.lower().endswith(".pdf") and pypdf:
        try:
            reader = pypdf.PdfReader(file_path)
            if len(reader.pages) > 0:
                text = reader.pages[0].extract_text().lower()
                if "spd" in text or "spray" in text or "pyrolysis" in text:
                    is_spd = True
        except:
            pass
            
    if is_spd:
        try:
            shutil.move(file_path, os.path.join(dest_holarc, filename))
            moved_spd += 1
            # print(f"Moved to Holarc SPD: {filename}")
        except Exception as e:
            print(f"Error moving {filename} to SPD: {e}")
    else:
        # If not SPD, check if it fits FTO (or just default to FTO since source is 'fto based')
        # We will be slightly stricter: check for "fto" or "fluorine", or if the user implied all rest are FTO.
        # Given the source folder is "fto based papers", it's safe to assume the rest are FTO papers.
        try:
            shutil.move(file_path, os.path.join(dest_fto, filename))
            moved_fto += 1
            # print(f"Moved to FTO Papers: {filename}")
        except Exception as e:
            print(f"Error moving {filename} to FTO: {e}")

print(f"Sorting Complete.")
print(f"Moved to Holarc_SPD: {moved_spd}")
print(f"Moved to FTO_Papers: {moved_fto}")
