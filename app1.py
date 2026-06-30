import streamlit as st
from PIL import Image, ImageDraw
import numpy as np
import io

def encode_invisible(cover, secret):
    cover = cover.convert('RGB')
    c_w, c_h = cover.size
    s_w, s_h = secret.size
    
    # 秘密画像をカバー画像サイズにリサイズして白黒化
    secret_gray = secret.convert('L').resize((c_w, c_h), Image.Resampling.LANCZOS)
    secret_arr = (np.array(secret_gray) > 128).astype(np.uint8)
    
    stego_arr = np.array(cover).copy()
    b_channel = stego_arr[:, :, 2]
    
    # 青チャンネルの最下位ビットを一旦リセットして秘密画像を埋め込み
    b_channel = (b_channel & 0xFE) | secret_arr
    stego_arr[:, :, 2] = b_channel
    
    # 【新機能】右下の角(残り数ピクセル)のカラー値自体に、サイズを直接数字として代入する
    # これにより、色のわずかな変化によるビットズレが100%起きなくなります
    stego_arr[c_h-1, c_w-1, 0] = s_w // 100  # 幅の上位2桁 (例: 7)
    stego_arr[c_h-1, c_w-1, 1] = s_w % 100   # 幅の下位2桁 (例: 50)
    stego_arr[c_h-1, c_w-1, 2] = s_h // 100  # 高さの上位2桁 (例: 10)
    stego_arr[c_h-1, c_w-2, 0] = s_h % 100   # 高さの下位2桁 (例: 50)
    
    return Image.fromarray(stego_arr)

def decode_invisible(stego):
    stego = stego.convert('RGB')
    stego_arr = np.array(stego)
    c_w, c_h = stego.width, stego.height
    
    # 右下の角から元のサイズ数値を直接足し算して復元
    try:
        s_w = int(stego_arr[c_h-1, c_w-1, 0]) * 100 + int(stego_arr[c_h-1, c_w-1, 1])
        s_h = int(stego_arr[c_h-1, c_w-1, 2]) * 100 + int(stego_arr[c_h-1, c_w-2, 0])
    except:
        s_w, s_h = c_w, c_h
        
    b_channel = stego_arr[:, :, 2]
    bits = b_channel & 1
    
    # 抽出した配列をそのまま白黒画像にする
    extracted_arr = bits * 255
    extracted_img = Image.fromarray(extracted_arr.astype(np.uint8))
    
    # 正確に読み取った元のサイズへダイレクトにリサイズ
    if 10 < s_w < 10000 and 10 < s_h < 10000:
        extracted_img = extracted_img.resize((s_w, s_h), Image.Resampling.LANCZOS)
        # 輪郭クッキリ2値化補正
        arr = np.array(extracted_img)
        arr = np.where(arr > 127, 255, 0).astype(np.uint8)
        extracted_img = Image.fromarray(arr)
        
    return extracted_img

def main():
    st.set_page_config(page_title="ステノグラフィー", layout="centered")
    st.title("ステノグラフィー（田中作）")
    
    tab1, tab2 = st.tabs(["つくる", "解読"])
    
    with tab1:
        cv_file = st.file_uploader("1. 元画像", type=["png", "jpg", "jpeg"], key="cv")
        sc_file = st.file_uploader("2. 隠す画像", type=["png", "jpg", "jpeg"], key="sc")
        
        if cv_file and sc_file:
            if st.button("合成する", type="primary"):
                out_img = encode_invisible(Image.open(cv_file), Image.open(sc_file))
                buf = io.BytesIO()
                out_img.save(buf, format="PNG")
                
                st.success("合成完了！")
                st.image(out_img, use_container_width=True)
                st.download_button(label="合成画像をダウンロード", data=buf.getvalue(), file_name="secret_hidden.png", mime="image/png")
                
    with tab2:
        st_file = st.file_uploader("合成したPNG画像を選択", type=["png"], key="st")
        
        if st_file:
            if st.button("解析する", type="primary"):
                ext_img = decode_invisible(Image.open(st_file))
                buf = io.BytesIO()
                ext_img.save(buf, format="PNG")
                
                st.success("解析成功！")
                st.image(ext_img, use_container_width=True)
                st.download_button(label="取り出した画像を保存", data=buf.getvalue(), file_name="extracted_perfect.png", mime="image/png")

if __name__ == "__main__":
    main()