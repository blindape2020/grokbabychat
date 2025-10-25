import tkinter as tk
from tkinter import ttk, simpledialog, messagebox
import random
import json
import os

DATA_FILE = "chat_data.json"

# ---------- Data Handling ----------
def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    return {}

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)

# ---------- Chat App ----------
class ChatApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Chat App with Memory, Variables, and Combo Replies")
        self.data = load_data()
        self.context_path = []  # memory: current branch path

        # --- Chat Window ---
        self.chat_display = tk.Text(root, wrap="word", state="disabled", height=20, width=60)
        self.chat_display.pack(padx=10, pady=10)

        self.entry = tk.Entry(root, width=50)
        self.entry.pack(side="left", padx=(10, 0), pady=(0, 10))
        self.entry.bind("<Return>", self.send_message)

        self.send_btn = tk.Button(root, text="Send", command=self.send_message)
        self.send_btn.pack(side="left", padx=5, pady=(0, 10))

        self.research_btn = tk.Button(root, text="Research", command=self.open_research_window)
        self.research_btn.pack(side="left", padx=5, pady=(0, 10))

        # Greeting
        self.post_message("Bot", "Hello. Let's chat.")

    # ---------- Chat ----------
    def post_message(self, sender, message):
        self.chat_display.config(state="normal")
        self.chat_display.insert("end", f"{sender}: {message}\n")
        self.chat_display.config(state="disabled")
        self.chat_display.see("end")

    def send_message(self, event=None):
        user_input = self.entry.get().strip()
        if not user_input:
            return
        self.post_message("You", user_input)
        self.entry.delete(0, "end")
        self.respond(user_input)

    # ---------- Respond ----------
    def respond(self, user_input):
        user_input_lower = user_input.lower()

        # Try in current context first
        node = self._get_data_node(self.context_path)
        response, new_path = self.find_response(node, user_input_lower, base_path=self.context_path)

        if not response:
            # Try globally
            response, new_path = self.find_response(self.data, user_input_lower)

        if response:
            self.context_path = new_path
            # Add combo reply (funny/fact/fiction/fantasy)
            combo = self.get_combo_reply()
            if combo:
                response = f"{response}  {combo}"
            # Short delay for realism
            self.root.after(300, lambda: self.post_message("Bot", response))
        else:
            self.context_path = []
            self.post_message("Bot", "I'm not sure what to say about that.")

    # ---------- Variable-Aware Deepest Search ----------
    def find_response(self, node, user_input, base_path=None):
        """
        Recursively search for a match with %variable support and choose the deepest match.
        Returns (response, path)
        """
        if base_path is None:
            base_path = []

        best_match = (None, base_path)
        best_depth = len(base_path)

        if isinstance(node, dict):
            # Check answers at this level
            if "_answers_" in node:
                if any(k.lower() in user_input for k in base_path):
                    answers = node["_answers_"]
                    if answers:
                        best_match = (random.choice(answers), base_path)
                        best_depth = len(base_path)

            for key, val in node.items():
                if key == "_answers_":
                    continue

                # Split key by % to create variable triggers
                triggers = [t.strip().lower() for t in key.split("%") if t.strip()]

                key_in_input = any(trigger in user_input for trigger in triggers)

                # Recurse deeper
                deeper_response, deeper_path = self.find_response(val, user_input, base_path + [key])

                if deeper_response:
                    depth = len(deeper_path)
                    if depth > best_depth:
                        best_match = (deeper_response, deeper_path)
                        best_depth = depth
                elif key_in_input:
                    # If folder matches but deeper doesn't, check direct answers
                    if isinstance(val, dict) and "_answers_" in val:
                        ans = val["_answers_"]
                        if ans:
                            depth = len(base_path) + 1
                            if depth > best_depth:
                                best_match = (random.choice(ans), base_path + [key])
                                best_depth = depth

        elif isinstance(node, list) and node:
            return random.choice(node), base_path

        return best_match

    # ---------- Combo Reply ----------
    def get_combo_reply(self):
        """Add a random follow-up from one of the combo folders if they exist."""
        combo_folders = ["funny", "fact", "fiction", "fantasy"]
        available = [f for f in combo_folders if f in self.data]

        if not available:
            return ""

        chosen = random.choice(available)
        branch = self.data.get(chosen)

        # If that folder has _answers_ or a list, get one
        responses = []
        if isinstance(branch, dict) and "_answers_" in branch:
            responses = branch["_answers_"]
        elif isinstance(branch, list):
            responses = branch

        # Or search recursively for something to say
        if not responses:
            responses = self._collect_all_answers(branch)

        if responses:
            return random.choice(responses)
        return ""

    def _collect_all_answers(self, node):
        """Recursively collect all _answers_ from a branch."""
        results = []
        if isinstance(node, dict):
            for k, v in node.items():
                if k == "_answers_" and isinstance(v, list):
                    results.extend(v)
                else:
                    results.extend(self._collect_all_answers(v))
        elif isinstance(node, list):
            results.extend(node)
        return results

    # ---------- Research Window ----------
    def open_research_window(self):
        self.research_window = tk.Toplevel(self.root)
        self.research_window.title("Nested Research Tree")

        self.tree = ttk.Treeview(self.research_window)
        self.tree.pack(fill="both", expand=True, side="left")

        self.update_tree()

        # Buttons
        btn_frame = tk.Frame(self.research_window)
        btn_frame.pack(side="right", fill="y")

        tk.Button(btn_frame, text="Add Folder", command=self.add_folder).pack(fill="x")
        tk.Button(btn_frame, text="Edit Folder", command=self.edit_folder).pack(fill="x")
        tk.Button(btn_frame, text="Delete Folder", command=self.delete_folder).pack(fill="x")
        tk.Button(btn_frame, text="Add Entry", command=self.add_entry).pack(fill="x")
        tk.Button(btn_frame, text="Edit Entry", command=self.edit_entry).pack(fill="x")
        tk.Button(btn_frame, text="Delete Entry", command=self.delete_entry).pack(fill="x")

    # ---------- Tree Management ----------
    def update_tree(self):
        self.tree.delete(*self.tree.get_children())
        self._populate_tree("", self.data)

    def _populate_tree(self, parent, node):
        if isinstance(node, dict):
            for key, val in node.items():
                if key == "_answers_":
                    for entry in val:
                        self.tree.insert(parent, "end", text=entry, tags=("answer",))
                else:
                    item_id = self.tree.insert(parent, "end", text=key, tags=("folder",))
                    self._populate_tree(item_id, val)
        elif isinstance(node, list):
            for entry in node:
                self.tree.insert(parent, "end", text=entry, tags=("answer",))

    def _get_node_path(self, item_id):
        path = []
        while item_id:
            item = self.tree.item(item_id)
            path.insert(0, item["text"])
            item_id = self.tree.parent(item_id)
        return path

    def _get_data_node(self, path, create_missing=False):
        node = self.data
        for p in path:
            if not isinstance(node, dict) or p not in node:
                if create_missing:
                    node[p] = {}
                else:
                    return None
            node = node[p]
        return node

    def add_folder(self):
        selected = self.tree.selection()
        if selected:
            path = self._get_node_path(selected[0])
            parent_node = self._get_data_node(path)
        else:
            parent_node = self.data

        if isinstance(parent_node, list):
            messagebox.showinfo("Info", "Cannot add folder inside an entry.")
            return

        name = simpledialog.askstring("New Folder", "Enter folder name:")
        if not name:
            return

        parent_node[name] = {}
        save_data(self.data)
        self.update_tree()

    def edit_folder(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("Info", "Select a folder to edit.")
            return

        item_id = selected[0]
        tags = self.tree.item(item_id)["tags"]
        if "folder" not in tags:
            messagebox.showinfo("Info", "Selected item is not a folder.")
            return

        old_name = self.tree.item(item_id)["text"]
        new_name = simpledialog.askstring("Edit Folder", "Enter new folder name:", initialvalue=old_name)
        if not new_name or new_name == old_name:
            return

        path = self._get_node_path(item_id)
        if len(path) == 1:
            # Root level
            if new_name in self.data:
                messagebox.showerror("Error", "Folder name already exists.")
                return
            self.data[new_name] = self.data.pop(old_name)
        else:
            parent_path = path[:-1]
            parent = self._get_data_node(parent_path)
            if new_name in parent:
                messagebox.showerror("Error", "Folder name already exists.")
                return
            parent[new_name] = parent.pop(old_name)

        save_data(self.data)
        self.update_tree()

    def delete_folder(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("Info", "Select something to delete.")
            return

        path = self._get_node_path(selected[0])
        if len(path) == 1:
            del self.data[path[0]]
        else:
            parent = self._get_data_node(path[:-1])
            del parent[path[-1]]
        save_data(self.data)
        self.update_tree()

    def add_entry(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("Info", "Select a folder first.")
            return

        path = self._get_node_path(selected[0])
        node = self._get_data_node(path)

        if isinstance(node, list):
            entry_text = simpledialog.askstring("New Entry", "Add new answer:")
            if entry_text:
                node.append(entry_text)
                save_data(self.data)
                self.update_tree()
            return

        if isinstance(node, dict):
            entry_text = simpledialog.askstring("New Entry", f"Add answer to '{path[-1]}':")
            if not entry_text:
                return
            if "_answers_" not in node:
                node["_answers_"] = []
            node["_answers_"].append(entry_text)
            save_data(self.data)
            self.update_tree()

    def edit_entry(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("Info", "Select an entry to edit.")
            return

        item_id = selected[0]
        tags = self.tree.item(item_id)["tags"]
        if "answer" not in tags:
            messagebox.showinfo("Info", "Selected item is not an entry.")
            return

        old_text = self.tree.item(item_id)["text"]
        new_text = simpledialog.askstring("Edit Entry", "Enter new entry text:", initialvalue=old_text)
        if not new_text or new_text == old_text:
            return

        path = self._get_node_path(item_id)
        parent_path = path[:-1]
        parent = self._get_data_node(parent_path)

        if isinstance(parent, dict) and "_answers_" in parent:
            if old_text in parent["_answers_"]:
                idx = parent["_answers_"].index(old_text)
                parent["_answers_"][idx] = new_text
        elif isinstance(parent, list):
            if old_text in parent:
                idx = parent.index(old_text)
                parent[idx] = new_text

        save_data(self.data)
        self.update_tree()

    def delete_entry(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("Info", "Select an entry to delete.")
            return

        path = self._get_node_path(selected[0])
        parent = self._get_data_node(path[:-1])
        key = path[-1]

        if isinstance(parent, list):
            if key in parent:
                parent.remove(key)
        elif isinstance(parent, dict):
            if "_answers_" in parent and key in parent["_answers_"]:
                parent["_answers_"].remove(key)
            elif key in parent:
                parent.pop(key, None)

        save_data(self.data)
        self.update_tree()

# ---------- Run ----------
if __name__ == "__main__":
    root = tk.Tk()
    app = ChatApp(root)
    root.mainloop()