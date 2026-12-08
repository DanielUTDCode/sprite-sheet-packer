import math
import re
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageDraw, ImageTk, UnidentifiedImageError


MAX_PIXELS = 32_000_000
MAX_FRAMES = 256


def natural_key(path):
    """Sort numbered names so frame_2 comes before frame_10.

    :param path: Path of an input frame.
    :return: Comparable pieces of its filename.
    """
    return [int(part) if part.isdigit() else part.casefold()
            for part in re.split(r"(\d+)", Path(path).name)]


def load_frames(paths):
    """Read PNGs into independent RGBA images without changing source files.

    :param paths: Ordered input paths.
    :return: List of (path, image) tuples.
    """
    if not paths:
        raise ValueError("This folder has no PNG files. Choose another folder.")
    if len(paths) > MAX_FRAMES:
        raise ValueError(f"Choose at most {MAX_FRAMES} frames at a time.")
    frames = []
    pixels = 0
    for path in paths:
        try:
            with Image.open(path) as image:
                if image.format != "PNG":
                    raise ValueError(f"{Path(path).name} is not a PNG image.")
                pixels += image.width * image.height
                if pixels > MAX_PIXELS:
                    raise ValueError("These frames are too large together. Use smaller PNGs.")
                frames.append((Path(path), image.convert("RGBA")))
        except (OSError, UnidentifiedImageError) as error:
            raise ValueError(f"Could not open {Path(path).name}. Try a valid PNG.") from error
    return frames


def build_sheet(frames, columns, padding):
    """Center frames in equal cells, retaining their original pixels and alpha.

    :param frames: Ordered (path, RGBA image) tuples.
    :param columns: Positive number of grid columns.
    :param padding: Empty pixels around each frame inside its cell.
    :return: Sheet and grid information.
    """
    if not frames:
        raise ValueError("Load some frames first.")
    if not 1 <= columns <= MAX_FRAMES:
        raise ValueError(f"Columns must be a whole number from 1 to {MAX_FRAMES}.")
    if not 0 <= padding <= 64:
        raise ValueError("Padding must be a whole number from 0 to 64.")
    cell_width = max(image.width for path, image in frames) + padding * 2
    cell_height = max(image.height for path, image in frames) + padding * 2
    rows = math.ceil(len(frames) / columns)
    width, height = cell_width * columns, cell_height * rows
    if width * height > MAX_PIXELS:
        raise ValueError("The sheet is too large. Reduce columns, padding, or frame size.")
    sheet = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    records = []
    for index, (path, image) in enumerate(frames):
        row, column = index // columns, index % columns
        left = (cell_width - image.width) // 2
        top = (cell_height - image.height) // 2
        x, y = column * cell_width + left, row * cell_height + top
        # Direct copying preserves the original alpha, including semitransparent edges.
        sheet.paste(image, (x, y))
        records.append({"name": path.name, "index": index,
                        "x": x, "y": y, "width": image.width, "height": image.height,
                        "cell_x": column * cell_width, "cell_y": row * cell_height})
    metadata = {"sheet_width": width, "sheet_height": height,
                "columns": columns, "rows": rows, "cell_width": cell_width,
                "cell_height": cell_height, "padding": padding, "frames": records}
    return sheet, metadata


def make_preview(image, available_width, available_height, background):
    """Fit a preview onto a checkerboard or solid background; do not alter export.

    :return: RGB preview for the interface.
    """
    width = max(40, int(available_width))
    height = max(40, int(available_height))
    scale = min(width / image.width, height / image.height, 6)
    size = (max(1, int(image.width * scale)), max(1, int(image.height * scale)))
    resized = image.resize(size, Image.Resampling.NEAREST)
    preview = Image.new("RGBA", size, background if background != "Checkerboard" else "#e2e7ed")
    if background == "Checkerboard":
        draw = ImageDraw.Draw(preview)
        for y in range(0, size[1], 12):
            for x in range(0, size[0], 12):
                if (x // 12 + y // 12) % 2 == 0:
                    draw.rectangle((x, y, x + 11, y + 11), fill="#f5f7fa")
    preview.alpha_composite(resized)
    return preview.convert("RGB")


class SpriteSheetApp:
    """A form for choosing frames and saving a sprite sheet."""

    def __init__(self, window):
        self.window = window
        self.frames = []
        self.sheet = None
        self.photo = None
        self.folder = tk.StringVar()
        self.columns = tk.StringVar(value="4")
        self.info = tk.StringVar()

        window.title("Sprite Sheet Packer")
        window.geometry("800x560")
        window.minsize(680, 440)
        form = ttk.Frame(window, padding=10)
        form.pack(fill="both", expand=True)

        folder_row = ttk.Frame(form)
        folder_row.pack(fill="x")
        ttk.Label(folder_row, text="Folder:").pack(side="left", padx=(0, 6))
        ttk.Entry(folder_row, textvariable=self.folder, state="readonly").pack(side="left", fill="x", expand=True)
        ttk.Button(folder_row, text="Browse...", command=self.open_folder).pack(side="left", padx=(6, 0))

        settings = ttk.Frame(form)
        settings.pack(fill="x", pady=10)
        ttk.Label(settings, text="Columns:").pack(side="left", padx=(0, 6))
        ttk.Spinbox(settings, from_=1, to=256, textvariable=self.columns, width=5).pack(side="left")
        ttk.Button(settings, text="Generate", command=self.generate).pack(side="left", padx=10)
        self.save_button = ttk.Button(settings, text="Save PNG...", command=self.save, state="disabled")
        self.save_button.pack(side="left")

        pictures = ttk.Frame(form)
        pictures.pack(fill="both", expand=True)
        self.file_list = tk.Listbox(pictures, width=22, exportselection=False)
        self.file_list.pack(side="left", fill="y", padx=(0, 10))
        self.canvas = tk.Canvas(pictures, highlightthickness=1)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.canvas.bind("<Configure>", self.show_preview)
        ttk.Label(form, textvariable=self.info).pack(anchor="w", pady=(8, 0))

    def open_folder(self):
        """Load PNG files from the selected folder."""
        folder = filedialog.askdirectory(parent=self.window)
        if not folder:
            return
        try:
            paths = []
            for path in Path(folder).iterdir():
                if path.is_file() and path.suffix.lower() == ".png":
                    paths.append(path)
            paths.sort(key=natural_key)
            frames = load_frames(paths)
        except (OSError, ValueError, Image.DecompressionBombError) as error:
            messagebox.showerror("Open folder", str(error), parent=self.window)
            return
        self.frames = frames
        self.folder.set(folder)
        self.file_list.delete(0, "end")
        for path, image in self.frames:
            self.file_list.insert("end", path.name)
        self.generate()

    def generate(self):
        """Build the grid using the column count in the form."""
        self.sheet = None
        self.canvas.delete("all")
        self.info.set("")
        self.save_button.configure(state="disabled")
        if not self.frames:
            return
        try:
            columns = int(self.columns.get())
        except ValueError:
            messagebox.showerror("Columns", "Enter a whole number.", parent=self.window)
            return
        try:
            self.sheet, data = build_sheet(self.frames, columns, 0)
        except ValueError as error:
            messagebox.showerror("Generate", str(error), parent=self.window)
            return
        self.info.set(f"Frames: {len(self.frames)}    Grid: {columns} x {data['rows']}    Size: {self.sheet.width} x {self.sheet.height}")
        self.save_button.configure(state="normal")
        self.show_preview()

    def show_preview(self, event=None):
        """Fit the sheet in the preview without changing the saved image."""
        if self.sheet is None:
            return
        width = max(40, self.canvas.winfo_width() - 12)
        height = max(40, self.canvas.winfo_height() - 12)
        picture = make_preview(self.sheet, width, height, "Checkerboard")
        self.photo = ImageTk.PhotoImage(picture, master=self.window)
        self.canvas.delete("all")
        self.canvas.create_image(6, 6, image=self.photo, anchor="nw")

    def save(self):
        """Choose an output filename and save the transparent PNG."""
        self.generate()
        if self.sheet is None:
            return
        filename = filedialog.asksaveasfilename(parent=self.window, initialfile="sprite_sheet.png", defaultextension=".png", filetypes=[("PNG image", "*.png")])
        if not filename:
            return
        destination = Path(filename)
        if destination.suffix.lower() != ".png":
            messagebox.showerror("Save", "Use a .png filename.", parent=self.window)
            return
        for path, image in self.frames:
            if path.resolve() == destination.resolve():
                messagebox.showerror("Save", "Choose a new filename.", parent=self.window)
                return
        try:
            self.sheet.save(destination, format="PNG")
        except OSError as error:
            messagebox.showerror("Save", str(error), parent=self.window)
            return
        self.info.set(f"Saved: {destination.name}    {self.sheet.width} x {self.sheet.height}")


def main():
    """Start the program."""
    window = tk.Tk()
    SpriteSheetApp(window)
    window.mainloop()


if __name__ == "__main__":
    main()
