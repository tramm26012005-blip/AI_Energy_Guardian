"""Trợ lý giọng nói và hỗ trợ điền biểu mẫu xác thực."""

import io
import base64
from gtts import gTTS
import streamlit as st

def generate_tts_base64(text: str, lang: str = 'vi') -> str:
    """Tạo file âm thanh MP3 từ văn bản và mã hóa base64"""
    try:
        tts = gTTS(text=text, lang=lang)
        buf = io.BytesIO()
        tts.write_to_fp(buf)
        buf.seek(0)
        return base64.b64encode(buf.read()).decode()
    except Exception:
        return ""

def speak_audio(text: str):
    """Phát âm thanh giọng nói Tiếng Việt trực tiếp trên giao diện Web"""
    b64 = generate_tts_base64(text)
    if b64:
        st.markdown(f"""
        <audio autoplay style="display: none;">
            <source src="data:audio/mp3;base64,{b64}" type="audio/mp3">
        </audio>
        """, unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <script>
        if ('speechSynthesis' in window) {{
            const utterance = new SpeechSynthesisUtterance("{text}");
            utterance.lang = "vi-VN";
            utterance.rate = 1.0;
            window.speechSynthesis.speak(utterance);
        }}
        </script>
        """, unsafe_allow_html=True)

def render_voice_overview(role, overview_page):
    """Navigate within the current authenticated role."""
    commands = {"admin": ("admin", "quản trị"), "user": ("user", "user 1", "user một", "người dùng")}
    account = st.session_state.get("user") or {}
    if not st.session_state.get("logged_in") or account.get("role") != role or role not in commands:
        return

    import json

    with st.popover("Điều hướng bằng giọng nói", icon=":material/mic:", width="stretch"):
        command = "Admin" if role == "admin" else "User"
        st.caption(f'Bấm micro và nói “{command}” để về trang Tổng quan.')
        st.iframe("""
        <button id="mic" style="border:0;border-radius:20px;padding:8px 16px;background:#087c52;color:white;cursor:pointer">🎙 Bấm để nói</button>
        <p id="status" role="status" style="font:14px system-ui;margin:6px 0"></p>
        <script>
        const button = document.getElementById("mic");
        const status = document.getElementById("status");
        const commands = __COMMANDS__;
        button.addEventListener("click", () => {
            const Speech = window.SpeechRecognition || window.webkitSpeechRecognition;
            if (!Speech) {
                status.textContent = "Trình duyệt chưa hỗ trợ micro. Hãy dùng nút mở Tổng quan.";
                return;
            }
            const recognition = new Speech();
            recognition.lang = "vi-VN";
            button.disabled = true;
            status.textContent = "Đang mở micro…";
            recognition.onstart = () => { status.textContent = "Đang nghe…"; };
            recognition.onerror = () => { status.textContent = "Không nhận được giọng nói. Kiểm tra quyền micro rồi thử lại."; };
            recognition.onend = () => {
                button.disabled = false;
                if (status.textContent === "Đang nghe…") status.textContent = "Chưa nghe rõ. Hãy thử lại.";
            };
            recognition.onresult = (event) => {
                const words = event.results[0][0].transcript.toLowerCase().trim().replace(/[.!?]+$/, "");
                if (!commands.includes(words)) {
                    status.textContent = "Lệnh không khớp với vai trò đang đăng nhập.";
                    return;
                }
                try {
                    const target = window.parent.document.querySelector(".st-key-voice_open_overview button");
                    if (!target) throw new Error();
                    status.textContent = "Đang mở Tổng quan…";
                    target.click();
                } catch {
                    status.textContent = "Hãy bấm nút mở Tổng quan ở bên dưới.";
                }
            };
            try { recognition.start(); } catch {
                button.disabled = false;
                status.textContent = "Không mở được micro.";
            }
        });
        </script>
        """.replace("__COMMANDS__", json.dumps(commands[role])), height=95)
        if st.button("Mở Tổng quan", key="voice_open_overview", width="stretch"):
            st.switch_page(overview_page)


def get_voice_login_component_html(is_dark: bool = False, *, otp: bool = False, account_only: bool = False) -> str:
    bg_style = "linear-gradient(135deg, rgba(6, 78, 59, 0.85) 0%, rgba(15, 23, 42, 0.95) 100%)" if is_dark else "linear-gradient(135deg, rgba(235, 248, 255, 0.95) 0%, rgba(220, 252, 240, 0.95) 100%)"
    title_color = "#34d399" if is_dark else "#065f46"
    desc_color = "#cbd5e1" if is_dark else "#475569"

    html_code = """
    <div class="voice-panel __VOICE_VARIANT__" style="
        background: __BG_STYLE__;
        border: 1px solid #63cbb0;
        border-radius: 18px;
        padding: 12px;
        text-align: center;
        margin: 0;
        box-shadow: 0 4px 12px rgba(16, 130, 96, 0.12);
        font-family: 'Segoe UI', -apple-system, Roboto, sans-serif;
    ">
        <div class="voice-art" aria-hidden="true"><span class="voice-robot"><i></i><i></i></span><b>▂▅█▅▂</b></div>
        <div class="voice-copy">
        <div style="margin-bottom: 2px;">
            <span class="voice-classic-icon" aria-hidden="true">🤖</span>
            <span style="font-weight: 800; color: __TITLE_COLOR__; font-size: 0.88rem; letter-spacing: -0.2px;">
                __VOICE_TITLE__
            </span>
        </div>
        
        <p style="font-size: 0.78rem; color: __DESC_COLOR__; margin: 0 0 6px 0; line-height: 1.2;">
            __VOICE_HELP__
        </p>

        <!-- Nút Micro to tròn phát sáng -->
        <div style="display: flex; justify-content: center; margin-bottom: 0;">
            <button id="btnVoiceAuto" type="button" onclick="startAutoVoiceLogin()" style="
                background: linear-gradient(105deg, #25c449, #007c60);
                border: none;
                border-radius: 25px;
                padding: 7px 13px;
                font-size: 0.82rem;
                font-weight: 700;
                color: #ffffff;
                cursor: pointer;
                box-shadow: 0 4px 12px rgba(16, 185, 129, 0.32);
                display: inline-flex;
                align-items: center;
                gap: 6px;
                min-height: 35px;
                transition: all 0.22s ease;
            ">
                <span id="micIconStatus" style="font-size: 1.15rem;">🎙️</span>
                <span id="txtVoiceStatus">Bấm để nói</span>
            </button>
        </div>

        <div id="lblVoiceResult" style="
            font-size: 0.75rem;
            font-weight: 600;
            color: #0f766e;
            min-height: 14px;
            margin-top: 2px;
            line-height: 1.1;
            display: none;
        ">
        </div>
        </div>
    </div>

    <style>
    .voice-panel { display: grid; grid-template-columns: 74px minmax(0, 1fr); align-items: center; gap: 12px; }
    .voice-copy { min-width: 0; }
    .voice-panel.classic { position: relative; display: block; padding: 12px 14px !important; }
    .voice-panel.classic .voice-art { display: none; }
    .voice-classic-icon { display: none; }
    .voice-panel.classic .voice-classic-icon { display: inline-block; margin-right: 6px; }
    .voice-panel.classic #btnVoiceAuto {
        background: linear-gradient(100deg, #25cf9f, #064fe9) !important;
        width: min(100%, 310px); justify-content: center; min-height: 42px;
    }
    .voice-art { display: grid; place-items: center; position: relative; min-height: 72px;
        border-radius: 16px; background: radial-gradient(ellipse at bottom left,#b3eed5,transparent 82%); }
    .voice-robot { display: flex; box-sizing: border-box; align-items: center; justify-content: center; gap: 6px;
        position: relative; width: 52px; height: 36px; border: 6px solid #eefefa; border-radius: 19px;
        background: #123743; box-shadow: 0 3px 8px #07684a60; }
    .voice-robot::before { content: ""; position: absolute; top: -15px; width: 7px; height: 7px;
        border-radius: 50%; background: #18ae5b; box-shadow: 0 4px #18ae5b; }
    .voice-robot i { width: 7px; height: 5px; border: 2px solid #d7fff3; border-bottom: 0; border-radius: 7px 7px 0 0; }
    .voice-art b { position: absolute; right: 3px; bottom: 2px; color: #078452; background: #effff8;
        padding: 2px 5px; border-radius: 20px; font-size: 11px; }
    #btnVoiceAuto:focus-visible { outline: 2px solid #075b3f; outline-offset: 2px; }
    @media (max-width: 290px) { .voice-panel { grid-template-columns: 1fr; } .voice-art { display: none; } }
    html, body {
        margin: 0 !important;
        padding: 2px 2px 8px 2px !important;
        overflow: hidden !important;
        background: transparent !important;
    }
    @keyframes mic-pulse {
        0% { transform: scale(0.97); box-shadow: 0 0 0 0 rgba(239, 68, 68, 0.7); }
        70% { transform: scale(1.05); box-shadow: 0 0 0 16px rgba(239, 68, 68, 0); }
        100% { transform: scale(0.97); box-shadow: 0 0 0 0 rgba(239, 68, 68, 0); }
    }
    .listening-pulse {
        animation: mic-pulse 1.2s infinite !important;
        background: linear-gradient(135deg, #ef4444 0%, #f59e0b 100%) !important;
    }
    </style>

    <script>
    let recEngine = null;
    let isBusy = false;

    function doVoiceAction(transcript) {
        const label = "__VOICE_INPUT__";
        if (label === "quick_navigation") {
            const command = transcript.toLowerCase().trim().replace(/[.!?]+$/, "");
            const key = ["admin", "quản trị"].includes(command) ? "quick_open_admin"
                : ["user", "user1", "user 1", "user một", "người dùng"].includes(command) ? "quick_open_user" : "";
            const target = key && window.parent.document.querySelector(".st-key-" + key + " button");
            if (!target || target.disabled) return false;
            target.click();
            return "Đang kiểm tra phiên đăng nhập…";
        }
        const input = window.parent.document.querySelector('input[placeholder="' + label + '"]');
        if (!input) return false;
        const form = input.closest('[data-testid="stForm"]');
        const submit = form?.querySelector('[data-testid="stFormSubmitButton"] button');
        const accountOnly = label === "👤  Tên đăng nhập hoặc Email";
        const password = accountOnly ? form?.querySelector('input[type="password"], input[placeholder="🔒  Mật khẩu"]') : null;
        const shouldSubmit = !accountOnly || Boolean(password?.value);
        if (shouldSubmit && (!submit || submit.disabled)) return false;
        let value = transcript.toLowerCase().trim();
        if (label === "OTP qua micro") {
            const digits = {"không":"0","một":"1","hai":"2","ba":"3","bốn":"4","tư":"4","năm":"5","lăm":"5","sáu":"6","bảy":"7","tám":"8","chín":"9"};
            value = value.replace(/[.,]/g, " ").split(/ +/).map(word => digits[word] ?? word).join("");
            if (!/^[0-9]{6}$/.test(value)) return false;
        } else {
            value = value.replace(/[.!?]+$/, "");
            if (accountOnly && ["user 1", "user một"].includes(value)) value = "user1";
        }
        if (!value) return false;
        const setter = Object.getOwnPropertyDescriptor(window.parent.HTMLInputElement.prototype, "value").set;
        input.focus({preventScroll: true});
        setter.call(input, value);
        input.dispatchEvent(new window.parent.Event("input", {bubbles: true}));
        window.setTimeout(() => {
            input.blur();
            if (shouldSubmit) window.setTimeout(() => {
                if (!accountOnly || password?.value) submit.click();
            }, 100);
        }, 100);
        return shouldSubmit ? "Đang gửi thông tin để xác thực…" : "Đã điền tài khoản. Hãy nhập mật khẩu.";
    }

    function startAutoVoiceLogin() {
        const btn = document.getElementById('btnVoiceAuto');
        const txt = document.getElementById('txtVoiceStatus');
        const lbl = document.getElementById('lblVoiceResult');
        lbl.style.display = 'block';
        lbl.style.color = '__TITLE_COLOR__';
        lbl.textContent = "Đang mở micro…";

        const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (!SpeechRec) {
            lbl.innerHTML = "⚠️ Trình duyệt chưa hỗ trợ! Vui lòng mở bằng Google Chrome, Cốc Cốc hoặc Edge.";
            lbl.style.color = "#dc2626";
            return;
        }

        if (isBusy) {
            if (recEngine) {
                try { recEngine.stop(); } catch(e) {}
            }
            return;
        }

        try {
            recEngine = new SpeechRec();
            recEngine.lang = 'vi-VN';
            recEngine.continuous = false; // TỰ ĐỘNG DỪNG KHI DỨT LỜI (VAD)
            recEngine.interimResults = false;
            recEngine.maxAlternatives = 1;

            recEngine.onstart = function() {
                isBusy = true;
                btn.classList.add('listening-pulse');
                txt.innerText = "🔴 ĐANG LẮNG NGHE... HÃY NÓI!";
                lbl.style.display = 'block';
                lbl.innerHTML = "🔴 <b>ĐANG LẮNG NGHE…</b>";
                lbl.style.color = "#dc2626";
            };

            // KHI NGƯỜI DÙNG DỪNG NÓI: TRÌNH DUYỆT TỰ ĐỘNG BẮT VĂN BẢN (KHÔNG BẤM LƯU)
            recEngine.onresult = function(event) {
                isBusy = false;
                btn.classList.remove('listening-pulse');
                const transcript = event.results[0][0].transcript.trim();

                btn.style.background = "linear-gradient(135deg, #10b981 0%, #059669 100%)";
                txt.innerText = "⚡ ĐÃ NHẬN DIỆN!";
                try {
                    const status = doVoiceAction(transcript);
                    if (status) {
                        lbl.style.color = "__TITLE_COLOR__";
                        lbl.textContent = status;
                        setTimeout(() => {
                            if (lbl.textContent === "Đang gửi thông tin để xác thực…") {
                                lbl.textContent = "Kiểm tra thông báo ở biểu mẫu đăng nhập bên dưới.";
                            }
                        }, 12000);
                    } else {
                        lbl.textContent = "Chưa điền được thông tin. Thử lại hoặc chọn nhập tay.";
                    }
                } catch {
                    lbl.textContent = "Trình duyệt không cho phép thao tác qua micro. Bạn vẫn có thể đăng nhập bằng mật khẩu.";
                }
                txt.textContent = "Bấm để nói";
            };

            recEngine.onerror = function(event) {
                isBusy = false;
                btn.classList.remove('listening-pulse');
                txt.innerText = "Bấm để nói";
                let errText = "⚠️ <b>CHƯA NGHE RÕ:</b> Vui lòng bấm Micro nói lại to, rõ ràng hơn!";
                if (event.error === 'not-allowed') {
                    errText = "⚠️ <b>CHƯA CHO PHÉP MICRO:</b> Vui lòng bấm vào icon 🔒 trên thanh địa chỉ để Cho phép (Allow) Microphone!";
                }
                lbl.innerHTML = errText;
                lbl.style.color = "#d97706";
            };

            recEngine.onend = function() {
                isBusy = false;
                btn.classList.remove('listening-pulse');
                txt.textContent = "Bấm để nói";
                if (lbl.textContent.includes("ĐANG LẮNG NGHE")) {
                    lbl.textContent = "Chưa nghe được lời nói. Thử lại hoặc chọn nhập tay.";
                }
            };

            recEngine.start();
        } catch (err) {
            isBusy = false;
            btn.classList.remove('listening-pulse');
            lbl.textContent = "Không mở được micro. Kiểm tra quyền truy cập hoặc chọn nhập tay.";
            lbl.style.color = "#dc2626";
        }
    }
    </script>
    """
    if account_only:
        html_code = html_code.replace("Bấm để nói", "BẤM VÀO ĐÂY ĐỂ NÓI")
    return html_code.replace("__VOICE_VARIANT__", "classic" if account_only else "").replace("__BG_STYLE__", bg_style).replace("__TITLE_COLOR__", title_color).replace("__VOICE_TITLE__", "MỞ NHANH BẰNG GIỌNG NÓI" if account_only else "Đăng nhập giọng nói + OTP").replace("__VOICE_INPUT__", "quick_navigation" if account_only else "OTP qua micro" if otp else "Tài khoản qua micro").replace("__VOICE_HELP__", "Nói Admin hoặc User để mở trang khi đã đăng nhập đúng vai trò." if account_only else "Đọc từng chữ số của mã OTP." if otp else "Đọc tên đăng nhập hoặc tên gọi đã đăng ký để nhận OTP.").replace("__DESC_COLOR__", desc_color)
