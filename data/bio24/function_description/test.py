import os

# Get path of the current script
base_path = os.path.dirname(os.path.abspath(__file__))

# Target subfolder name (relative to script)
subfolder_name = "H800"

# Join to get full path to the subfolder
target_folder = os.path.join(base_path, subfolder_name)

# List files in that folder
if os.path.exists(target_folder):
    files = os.listdir(target_folder)
    print("Files in folder:", target_folder)
    for f in files:
        print('222',f)
else:
    print("Folder does not exist:", target_folder)