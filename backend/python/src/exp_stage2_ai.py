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
        ("/Users/konomayuta/Downloads/test.png", "/Users/konomayuta/Downloads/スクリーンショット コンサート検索スマホ画面.png"),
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
