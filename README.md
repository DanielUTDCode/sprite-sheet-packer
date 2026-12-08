# Sprite Sheet Packer

## Demo
Demo Video: https://youtu.be/ghVExRAR7Qk

## GitHub Repository
https://github.com/DanielUTDCode/sprite-sheet-packer

## Description
This program takes a folder of PNG animation frames and puts them into one transparent sprite sheet. It is useful for game sprites and digital art because the frames do not have to be placed by hand.

Click Browse to choose the folder, enter a column count, and click Generate. The files are sorted by filename, with numbered names kept in order. The largest frame sets the cell size, and smaller frames are centered without being stretched. The preview shows the grid, and Save PNG saves the full-size transparent image.

The program uses Pillow for images and Tkinter for a basic desktop form. Division and remainder turn each frame number into a grid position. The new topic was connecting file dialogs, buttons, and image previews to the image-processing functions. A future improvement could be adding an animation preview.

## Run
From the project folder:

```sh
python3 -m pip install -r requirements.txt
python3 src/project.py
```

Use `python` or `python3` if that is your Python command. Python needs Tkinter support. All choices are made in the program window.

## Files
- `src/project.py`: the program.
- `requirements.txt`: the Pillow dependency.
- `samples/bouncing_blob/`: sample PNG frames.
- `samples/generate_sample.py`: creates the sample artwork.
- `examples/blob_sheet.png`: a sample exported sheet.
- `tests/test_project.py`: packing and transparency checks.
- `proposal.md`: the approved proposal.
- `DEMO_GUIDE.md`: recording and submission reminders.

## Checks
```sh
python3 -m unittest discover -s tests -v
```
