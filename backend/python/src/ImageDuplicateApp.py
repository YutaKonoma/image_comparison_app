import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageTk
import logic

import os
from pathlib import Path
from typing import Literal
from google import genai
from google.genai import types
from PIL import Image
from pydantic import BaseModel


class PairJudgment(BaseModel):
    keep: Literal["a", "b", "both", "discard_both"]
    confidence: float
    reason: str


def judge_pair(
    client: genai.Client,
    img_a_path: Path,
    img_b_path: Path,
    priority_rule: str,
    model_name: str = "gemini-3.5-flash-lite",
) -> PairJudgment:
    with Image.open(img_a_path) as im_a, Image.open(img_b_path) as im_b:
        a_rgb = im_a.convert("RGB")
        b_rgb = im_b.convert("RGB")
        a_res = f"{a_rgb.width}x{a_rgb.height}"
        b_res = f"{b_rgb.width}x{b_rgb.height}"

        a_thumb = a_rgb.copy()
        b_thumb = b_rgb.copy()
        a_thumb.thumbnail((1024, 1024))
        b_thumb.thumbnail((1024, 1024))

    prompt = f"""
    1枚目（画像A: 元解像度 {a_res}）と2枚目（画像B: 元解像度 {b_res}）を比較し、重複・優先度を判定してください。
    優先度ルール: {priority_rule}

    選択肢の意味:
    - "a": Aを残し、Bを削除候補にする
    - "b": Bを残し、Aを削除候補にする
    - "both": 類似していても別カット・別情報として両方残す
    - "discard_both": どちらも低品質・不要なので両方削除候補にする
    """

    print("[Gemini] API呼び出し開始")
    print(f"[Gemini] Model: {model_name}")
    
    response = client.models.generate_content(
        model=model_name,
        contents=[a_thumb, b_thumb, prompt],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=PairJudgment,
        ),
    )
    print("[Gemini] API応答取得成功")
    print(f"[Gemini] Response ID: {response.response_id}")
    print(f"[Gemini] Usage: {response.usage_metadata}")

    return PairJudgment.model_validate_json(response.text)


def main() -> None:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("環境変数 GEMINI_API_KEY を設定してください。")

    client = genai.Client(api_key=api_key)

    # ここに実験したいペアを直接指定（まずは1〜3組で試すのがおすすめ）
    test_pairs: list[tuple[str, str]] = [
        ("./test_imgs/sample_a1.jpg", "./test_imgs/sample_a2.jpg"),
    ]

    priority_rule = "高解像度・ピントが合っている・ブレやノイズが少ない・不要な余白や透かしがない方を優先"

    for raw_a, raw_b in test_pairs:
        path_a, path_b = Path(raw_a), Path(raw_b)
        if not path_a.exists() or not path_b.exists():
            print(f"[スキップ] ファイルが見つかりません: {path_a}, {path_b}")
            continue

        result = judge_pair(client, path_a, path_b, priority_rule)
        print("=" * 60)
        print(f"A: {path_a.name} / B: {path_b.name}")
        print(f"判定: {result.keep} (確信度: {result.confidence:.2f})")
        print(f"理由: {result.reason}")


if __name__ == "__main__":
    main()

class ImageDuplicateApp:
    def __init__(self, root):
        self.root = root
        self.root.title("")
        self.root.geometry("1000x800")
        self.current_folder = None
        self.create_widgets()

    def create_widgets(self):
        # --- 設定エリア ---
        config_frame = tk.LabelFrame(self.root, text="スキャン設定", padx=10, pady=10)
        config_frame.pack(fill=tk.X, padx=10, pady=10)

        self.btn_select = tk.Button(config_frame, text="フォルダを選択", command=self.select_folder)
        self.btn_select.pack(side=tk.LEFT, padx=5)

        tk.Label(config_frame, text="閾値:").pack(side=tk.LEFT, padx=5)
        self.threshold_scale = tk.Scale(config_frame, from_=0, to_=30, orient=tk.HORIZONTAL)
        self.threshold_scale.set(8)
        self.threshold_scale.pack(side=tk.LEFT, padx=5)

        self.btn_rescan = tk.Button(
            config_frame,
            text="🔄 このフォルダで再検索",
            command=self.run_scan,
            state=tk.DISABLED,
            bg="#d1e7ff",
        )
        self.btn_rescan.pack(side=tk.LEFT, padx=20)

        # --- 進捗表示エリア ---
        self.progress_frame = tk.Frame(self.root)
        self.progress_frame.pack(fill=tk.X, padx=15)
        self.progress_bar = ttk.Progressbar(self.progress_frame, orient="horizontal", mode="determinate")
        self.progress_bar.pack(fill=tk.X, pady=2)
        self.status_label = tk.Label(self.progress_frame, text="フォルダを選択してください")
        self.status_label.pack(side=tk.LEFT)

        # --- 結果表示エリア ---
        self.canvas = tk.Canvas(self.root)
        self.scrollbar = ttk.Scrollbar(self.root, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = tk.Frame(self.canvas)
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")),
        )
        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True, padx=10, pady=10)
        self.scrollbar.pack(side="right", fill="y")

    def select_folder(self):
        """フォルダを選択し、初回スキャンを実行する"""
        folder = filedialog.askdirectory()
        if folder:
            self.current_folder = folder
            self.btn_rescan.config(state=tk.NORMAL)
            self.run_scan()

    def run_scan(self):
        """現在のフォルダと閾値でスキャンを実行する"""
        if not self.current_folder:
            return

        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()

        def update_ui(current, total, filename):
            percent = (current / total) * 100 if total > 0 else 0
            self.progress_bar["value"] = percent
            self.status_label.config(text=f"スキャン中: {current}/{total}\n{filename[:20]}")
            self.root.update()

        thresh = self.threshold_scale.get()
        duplicates = logic.find_duplicates(
            self.current_folder,
            threshold=thresh,
            progress_callback=update_ui,
        )

        self.status_label.config(text=f"完了: {len(duplicates)}組の類似画像を発見", fg="green")
        self.display_results(duplicates)

    def display_results(self, duplicates):
        if not duplicates:
            messagebox.showinfo("結果", "類似画像は見つかりませんでした。")
            return

        for img_a, img_b in duplicates:
            row = tk.Frame(self.scrollable_frame, bd=1, relief=tk.GROOVE, pady=10)
            row.pack(fill=tk.X, padx=5, pady=5)
            self.add_preview(row, img_a, tk.LEFT)
            self.add_preview(row, img_b, tk.RIGHT)

    def add_preview(self, parent, path, side):
        frame = tk.Frame(parent, padx=10)
        frame.pack(side=side, expand=True)

        try:
            img = Image.open(path)
            img.thumbnail((200, 200))
            photo = ImageTk.PhotoImage(img)
            lbl = tk.Label(frame, image=photo)
            lbl.image = photo
            lbl.pack()
        except Exception:
            tk.Label(frame, text="読み込みエラー").pack()

        tk.Label(frame, text=os.path.basename(path), font=("", 8), wraplength=180).pack()

        btn_f = tk.Frame(frame)
        btn_f.pack(pady=5)
        tk.Button(
            btn_f,
            text="🗑 削除",
            bg="#ff4d4d",
            fg="white",
            command=lambda p=path, f=frame: self.confirm_delete(p, f),
        ).pack(side=tk.LEFT, padx=2)
        tk.Button(
            btn_f,
            text="📁 フォルダ",
            command=lambda p=path: logic.open_folder_at_path(p),
        ).pack(side=tk.LEFT, padx=2)

    def confirm_delete(self, path, frame):
        if messagebox.askyesno("削除確認", "この画像を削除しますか？"):
            if logic.delete_file(path):
                frame.destroy()


def open_duplicate_window(parent=None):
    """別GUIや他モジュールから呼び出すためのヘルパー関数"""
    if parent is None:
        root = tk.Tk()
        app = ImageDuplicateApp(root)
        root.mainloop()
        return app
    else:
        win = tk.Toplevel(parent)
        return ImageDuplicateApp(win)


if __name__ == "__main__":
    open_duplicate_window()
