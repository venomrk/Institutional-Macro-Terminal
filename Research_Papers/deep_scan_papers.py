
import os
import shutil
import glob
try:
    import pypdf
except ImportError:
    pypdf = None

# We'll check both destination folders in case files need to be moved between them
search_dirs = [
    r"C:\Users\raksh\Desktop\FTO_Papers",
    r"C:\Users\raksh\Desktop\Holarc_SPD"
]

dest_fto = r"C:\Users\raksh\Desktop\FTO_Papers"
dest_spd = r"C:\Users\raksh\Desktop\Holarc_SPD"

if not os.path.exists(dest_fto): os.makedirs(dest_fto)
if not os.path.exists(dest_spd): os.makedirs(dest_spd)

print("Starting deep scan (scraper)...")

# Collect all files first to avoid processing files multiple times if they move
files_to_process = []
for d in search_dirs:
    if os.path.exists(d):
        for f in glob.glob(os.path.join(d, "*")):
            files_to_process.append(f)

files_to_process = list(set(files_to_process)) # remove duplicates just in case

print(f"Checking {len(files_to_process)} files...")

moved_to_spd = 0
moved_to_fto = 0

for file_path in files_to_process:
    filename = os.path.basename(file_path)
    lower_name = filename.lower()
    
    # Priority Keywords
    # User specifically said "using holarc spd". 
    # Maybe "Holarc" -> "Hole Transport Layer"? But let's look for "holarc" specifically first.
    # And "SPD" -> "Spray Pyrolysis Deposition"
    
    is_spd = False
    is_holarc = False
    
    # Check filename first (fast)
    if "holarc" in lower_name: is_holarc = True
    if "spd" in lower_name or "spray" in lower_name or "pyrolysis" in lower_name: is_spd = True
    
    # Deep scan (slow but thorough)
    if file_path.lower().endswith(".pdf") and pypdf:
        try:
            reader = pypdf.PdfReader(file_path)
            # Scan more pages (up to 5? or all?)
            # Let's try 3 pages to be reasonably fast but thorough.
            num_pages = len(reader.pages)
            scan_pages = min(num_pages, 5) 
            
            full_text = ""
            for i in range(scan_pages):
                full_text += reader.pages[i].extract_text().lower() + " "
            
            if "holarc" in full_text: 
                is_holarc = True
                print(f"FOUND 'holarc' in text of: {filename}")
            
            if "spd" in full_text or "spray pyrolysis" in full_text: 
                is_spd = True
                
            # Maybe checking for "hole transport" if "holarc" is a misunderstanding?
            # But I'll stick to user's word unless I find literally 0 Holarc again.
            
        except Exception as e:
            # print(f"Error reading {filename}: {e}")
            pass

    # Logic:
    # If Holarc OR SPD -> moved to Holarc_SPD folder
    # Else -> moved to FTO_Papers folder
    
    target_dir = dest_fto
    if is_spd or is_holarc:
        target_dir = dest_spd
    
    # Move if not already there
    current_dir = os.path.dirname(file_path)
    if os.path.abspath(target_dir) != os.path.abspath(current_dir):
        try:
            shutil.move(file_path, os.path.join(target_dir, filename))
            if target_dir == dest_spd:
                moved_to_spd += 1
                # print(f"Moved to SPD: {filename}")
            else:
                moved_to_fto += 1
                # print(f"Moved to FTO: {filename}")
        except Exception as e:
            print(f"Error moving {filename}: {e}")

print("Re-sort Complete.")
print(f"Moved to Holarc_SPD (total actions): {moved_to_spd}")
print(f"Moved to FTO_Papers (total actions): {moved_to_fto}")

# Final counts
count_fto = len(glob.glob(os.path.join(dest_fto, "*")))
count_spd = len(glob.glob(os.path.join(dest_spd, "*")))
print(f"Final Count in FTO_Papers: {count_fto}")
print(f"Final Count in Holarc_SPD: {count_spd}")
