import gradio as gr
import os
import shutil
import pandas as pd

BASE_DIR = "models"

def safe_path(p):
    # Prevents escaping from Lora directory
    abs_p = os.path.abspath(os.path.join(BASE_DIR, p))
    base = os.path.abspath(BASE_DIR)
    if not abs_p.startswith(base):
        return BASE_DIR
    return abs_p

def list_dir(path=""):
    abs_path = safe_path(path)
    entries = []
    for f in sorted(os.listdir(abs_path)):
        fpath = os.path.join(abs_path, f)
        if os.path.isdir(fpath):
            # return as list-of-rows matching headers ["Name", "Type"]
            entries.append([f, "dir"])
        else:
            entries.append([f, "file"])
    # debug: print shape (optional)
    # print("list_dir ->", len(entries), "rows; first row:", entries[0] if entries else None)
    return entries, path

def go_to_dir(current, folder):
    new_path = os.path.join(current, folder)
    return list_dir(new_path)

def go_up(current):
    new_path = os.path.dirname(current.rstrip("/\\"))
    if new_path == "":
        return list_dir("")
    return list_dir(new_path)

def rename_file(current, old, new):
    abs_dir = safe_path(current)
    old_path = os.path.join(abs_dir, old)
    new_path = os.path.join(abs_dir, new)
    if os.path.exists(new_path):
        return gr.update(), gr.update(value="File exists!"), *list_dir(current)
    os.rename(old_path, new_path)
    return gr.update(), gr.update(value="Renamed!"), *list_dir(current)

def delete_file(current, fname):
    abs_dir = safe_path(current)
    fpath = os.path.join(abs_dir, fname)
    if os.path.isdir(fpath):
        shutil.rmtree(fpath)
    else:
        os.remove(fpath)
    return *list_dir(current),

def on_ui_tabs():
    with gr.Blocks() as tab:
        gr.Markdown("### File Manager")
        curr_dir = gr.State("")
        msg = gr.Textbox(label="Status", interactive=False, value="", max_lines=1)

        # File/folder listing area
        files_box = gr.Dataframe(
            headers=["Name", "Type"],
            datatype=["str", "str"],
            interactive=False,
            row_count=5
        )

        # Navigation buttons
        with gr.Row():
            up_btn = gr.Button("Up")
            reset_btn = gr.Button("Root")

        # Rename/delete UI
        with gr.Row():
            sel_file = gr.Textbox(label="Selected File", interactive=True)
            new_name = gr.Textbox(label="New Name (for Rename)", interactive=True)
        with gr.Row():
            rename_btn = gr.Button("Rename")
            del_btn = gr.Button("Delete")

        def select_item(evt: gr.SelectData, files_data, current):
            # evt.index might be an int or [row, col]; take the row
            row_idx = evt.index[0] if isinstance(evt.index, (list, tuple)) else evt.index

            # files_data could be a pandas.DataFrame (from Gradio preprocess) or a list-of-rows
            if hasattr(files_data, "iloc"):  # pandas DataFrame
                try:
                    row = files_data.iloc[row_idx]
                    # row could be a Series; extract first two columns as name, type
                    name = row.iloc[0]
                    typ  = row.iloc[1]
                    # convert DataFrame back to list-of-rows for returning (consistent)
                    files_rows = files_data.values.tolist()
                except Exception as e:
                    print("select_item: dataframe indexing failed:", e)
                    return gr.update(), current, "", ""
            else:
                # assume list-of-rows: [[name, type], ...]
                try:
                    name, typ = files_data[row_idx]
                    files_rows = files_data
                except Exception as e:
                    print("select_item: list indexing failed:", e)
                    return gr.update(), current, "", ""

            if typ == "dir":
                # go into folder: go_to_dir returns (entries, path)
                entries, new_path = go_to_dir(current, name)
                return entries, new_path, "", ""          # files_box, curr_dir, sel_file, msg
            else:
                # selecting a file: return the current listing (as rows), keep dir, set selected file
                return files_rows, current, name, ""


        files_box.select(select_item, [files_box, curr_dir], [files_box, curr_dir, sel_file, msg])

        up_btn.click(lambda p: go_up(p), curr_dir, [files_box, curr_dir])
        reset_btn.click(lambda: list_dir(""), None, [files_box, curr_dir])

        rename_btn.click(rename_file, [curr_dir, sel_file, new_name], [sel_file, msg, files_box, curr_dir])
        del_btn.click(delete_file, [curr_dir, sel_file], [files_box, curr_dir])

        # Initial load
        tab.load(lambda: list_dir(""), None, [files_box, curr_dir])
    return [(tab, "File Manager", "file_manager")]

try:
    from modules import script_callbacks
    script_callbacks.on_ui_tabs(on_ui_tabs)
except Exception as e:
    print(e)
