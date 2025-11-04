import random
from fractions import Fraction
from typing import List, Tuple
import numpy as np
import pandas as pd
import streamlit as st

# --- Difficulty Definitions ---
EASY_SIZES = [(2, 2), (3, 2), (2, 3)]
MEDIUM_SIZES = [(3, 3), (4, 3), (3, 4)]
HARD_SIZES = [(4, 4), (4, 5), (5, 4), (4, 8)]
DIFFICULTY_NAMES = {0: "EASY", 1: "MEDIUM", 2: "HARD"}
DIFFICULTY_INDICES = {"EASY": 0, "MEDIUM": 1, "HARD": 2}

# --- Game Configuration ---
STARTING_LIVES = 3
SCORE_PER_CORRECT = 100
STREAK_BONUS_MULTIPLIER = 25


# --- Core Functions ---
def calculate_rank_nullity(A: np.ndarray) -> tuple[int, int]:
    rank = np.linalg.matrix_rank(A)
    nullity = A.shape[1] - rank
    return int(rank), int(nullity)

def random_matrix(difficulty_level: int, low: int = -5, high: int = 5) -> np.ndarray:
    if difficulty_level == 0:
        sizes = EASY_SIZES
        rank_deficiency_chance = 0.30
    elif difficulty_level == 1:
        sizes = MEDIUM_SIZES
        rank_deficiency_chance = 0.50
    else:
        sizes = HARD_SIZES
        rank_deficiency_chance = 0.70

    m, n = random.choice(sizes)

    if random.random() < rank_deficiency_chance and min(m, n) > 1:
        k = random.randint(1, min(m, n) - 1)
        A = np.random.randint(low, high + 1, size=(m, k))
        B = np.random.randint(low, high + 1, size=(k, n))
        matrix = A @ B
    else:
        matrix = np.random.randint(low, high + 1, size=(m, n))
    return matrix

def to_fraction_matrix(A: np.ndarray) -> List[List[Fraction]]:
    return [[Fraction(int(A[i, j])) for j in range(A.shape[1])] for i in range(A.shape[0])]

def format_row(row: List[Fraction]) -> str:
    return "[" + "  ".join(str(x) for x in row) + "]"

def format_matrix_for_display(matrix: np.ndarray) -> str:
    str_matrix = matrix.astype(str)
    if str_matrix.size == 0:
        return "[]"
    col_widths = [max(len(cell) for cell in col) for col in str_matrix.T]
    output_lines = []
    for row in str_matrix:
        formatted_cells = [cell.rjust(width) for cell, width in zip(row, col_widths)]
        line = "  ".join(formatted_cells)
        line = f"[ {line} ]"
        output_lines.append(line)
    return "\n".join(output_lines)

def rref_with_steps(A: np.ndarray) -> Tuple[List[List[Fraction]], List[int], List[str]]:
    M = to_fraction_matrix(A)
    m, n = len(M), len(M[0]) if M else 0
    row = 0
    pivot_cols: List[int] = []
    steps: List[str] = []
    steps.append("Start with A:")
    for r in M:
        steps.append("  " + format_row(r))

    for col in range(n):
        if row >= m:
            break
        pivot = None
        for r in range(row, m):
            if M[r][col] != 0:
                pivot = r
                break
        if pivot is None:
            continue
        if pivot != row:
            M[row], M[pivot] = M[pivot], M[row]
            steps.append(f"\nSwap R{row+1} <-> R{pivot+1}:")
            for r in M:
                steps.append("  " + format_row(r))
        piv_val = M[row][col]
        if piv_val != 1:
            M[row] = [x / piv_val for x in M[row]]
            steps.append(
                f"\nScale R{row+1} by 1/{piv_val} to make leading 1 in column {col+1}:"
            )
            for r in M:
                steps.append("  " + format_row(r))
        for r in range(m):
            if r != row and M[r][col] != 0:
                factor = M[r][col]
                M[r] = [xr - factor * xrow for xr, xrow in zip(M[r], M[row])]
                steps.append(
                    f"\nR{r+1} := R{r+1} - ({factor}) * R{row+1} (zero column {col+1}):"
                )
                for rr in M:
                    steps.append("  " + format_row(rr))
        pivot_cols.append(col)
        row += 1

    steps.append("\nReduced Row Echelon Form (RREF):")
    for r in M:
        steps.append("  " + format_row(r))
    steps.append(f"\nPivot columns 1-based: {[c+1 for c in pivot_cols]}")
    return M, pivot_cols, steps


# --- Streamlit Interface ---
def initialize_session_state() -> None:
    if "game_state" not in st.session_state:
        st.session_state.game_state = "START"
    if "lives" not in st.session_state:
        st.session_state.lives = STARTING_LIVES
    if "score" not in st.session_state:
        st.session_state.score = 0
    if "current_streak" not in st.session_state:
        st.session_state.current_streak = 0

    if "difficulty_mode" not in st.session_state:
        st.session_state.difficulty_mode = "Dynamic (auto-adjusts)"
    if "difficulty_level" not in st.session_state:
        st.session_state.difficulty_level = 0
    if "consecutive_correct" not in st.session_state:
        st.session_state.consecutive_correct = 0
    if "consecutive_wrong" not in st.session_state:
        st.session_state.consecutive_wrong = 0
    if "matrix" not in st.session_state:
        st.session_state.matrix = random_matrix(st.session_state.difficulty_level)
    if "result" not in st.session_state:
        st.session_state.result = None

    if "feedback_message" not in st.session_state:
        st.session_state.feedback_message = ""
    if "level_up_message" not in st.session_state:
        st.session_state.level_up_message = ""
    if "level_down_message" not in st.session_state:
        st.session_state.level_down_message = ""

def apply_custom_styles():
    st.markdown("""
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Creepster&family=Nosifer&family=Eater&family=Special+Elite&display=swap');

            :root{
                --bg0:#0a0a0d;
                --bg1:#0f0f12;
                --pumpkin:#c77d3b;
                --ember:#a76430;
                --plum:#5a3d5e;
                --grape:#744b7c;
                --bone:#c2b8a3;
                --bone-dim:#a89e8b;
                --line:rgba(255,255,255,0.08);
                --glass:rgba(255,255,255,0.03);
                --glass-strong:rgba(255,255,255,0.06);
            }

            /* --- Global overlays --- */
            .fx-scanlines::before{
                content:"";
                position:fixed; inset:0;
                background: repeating-linear-gradient(
                    0deg,
                    rgba(255,255,255,0.04) 0px,
                    rgba(255,255,255,0.04) 1px,
                    transparent 2px,
                    transparent 3px
                );
                opacity:.18; mix-blend-mode:soft-light; pointer-events:none;
            }
            .fx-fog{
                position:fixed; inset:-40px 0 0 0; pointer-events:none;
                background:
                  radial-gradient(600px 200px at 10% 10%, rgba(255,255,255,0.04), transparent 70%),
                  radial-gradient(600px 200px at 80% 20%, rgba(255,255,255,0.035), transparent 70%),
                  radial-gradient(800px 260px at 30% 80%, rgba(255,255,255,0.03), transparent 70%);
                animation: fog-move 30s linear infinite;
                filter: blur(6px);
            }
            @keyframes fog-move{
                0%{ transform: translateX(-20px); }
                50%{ transform: translateX(20px); }
                100%{ transform: translateX(-20px); }
            }

            /* Flying bats */
            .bats{ position:fixed; left:0; right:0; top:8vh; pointer-events:none; height:0; }
            .bat{
                position:fixed; top:10vh; font-size:26px; opacity:.65;
                transform: rotate(6deg);
                animation: fly 14s linear infinite;
                text-shadow: 0 0 6px rgba(116,75,124,.25);
            }
            .bat:nth-child(2){ top:22vh; font-size:22px; animation-duration:18s; animation-delay:2s; opacity:.55 }
            .bat:nth-child(3){ top:35vh; font-size:28px; animation-duration:20s; animation-delay:4s; opacity:.6 }
            .bat:nth-child(4){ top:48vh; font-size:24px; animation-duration:16s; animation-delay:6s; opacity:.5 }
            .bat:nth-child(5){ top:60vh; font-size:20px; animation-duration:22s; animation-delay:8s; opacity:.45 }
            .bat:nth-child(6){ top:75vh; font-size:26px; animation-duration:19s; animation-delay:10s; opacity:.5 }
            @keyframes fly{
                0%   { left:-10vw; transform: translateY(0) rotate(6deg) }
                25%  { transform: translateY(-6px) rotate(2deg) }
                50%  { transform: translateY(0px) rotate(-4deg) }
                75%  { transform: translateY(6px) rotate(2deg) }
                100% { left:110vw; transform: translateY(0) rotate(6deg) }
            }

            /* Subtle motion + feedback */
            @keyframes float { 0%,100% { transform: translateY(0px) } 50% { transform: translateY(-6px) } }
            @keyframes flicker { 0%,100% { opacity: .92 } 50% { opacity: .82 } }
            @keyframes spooky_glow { 0%,100% { text-shadow: 0 0 6px rgba(199,125,59,0.35) } 50% { text-shadow: 0 0 10px rgba(199,125,59,0.25) } }
            @keyframes pulse { 0%,100% { box-shadow: 0 0 10px rgba(199,125,59,.18) } 50% { box-shadow: 0 0 18px rgba(199,125,59,.28) } }
            @keyframes shake { 0%,100% { transform: translateX(0) } 20% { transform: translateX(-4px) } 40% { transform: translateX(4px) } 60% { transform: translateX(-3px) } 80% { transform: translateX(3px) } }

            body, .stApp {
                background:
                  radial-gradient(900px 520px at 20% 20%, rgba(116,75,124,0.08), transparent 60%),
                  radial-gradient(900px 520px at 80% 70%, rgba(199,125,59,0.07), transparent 60%),
                  linear-gradient(180deg, var(--bg0) 0%, var(--bg1) 100%);
                font-family: 'Special Elite', cursive;
                color: var(--bone);
            }

            .game-board {
                background: linear-gradient(135deg, rgba(25, 18, 27, 0.85) 0%, rgba(13, 13, 16, 0.85) 100%);
                border: 1px solid var(--glass-strong);
                border-radius: 12px;
                padding: 22px;
                margin-bottom: 22px;
                box-shadow: 0 8px 22px rgba(0,0,0,0.35), inset 0 0 60px rgba(255,255,255,0.015);
                position: relative;
                transition: transform .2s ease, box-shadow .2s ease;
            }
            .game-board:hover{ transform: translateY(-2px); box-shadow: 0 10px 26px rgba(0,0,0,0.38) }
            .game-board::before { content:'🎃'; position:absolute; top:-14px; left:16px; font-size:1.4rem; opacity:.9; animation: float 4s ease-in-out infinite; filter: drop-shadow(0 0 4px rgba(199,125,59,.25)); }
            .game-board::after  { content:'👻'; position:absolute; top:-14px; right:16px; font-size:1.4rem; opacity:.9; animation: float 4s ease-in-out infinite 1.2s; filter: drop-shadow(0 0 4px rgba(116,75,124,.22)); }

            /* Header typography base (no gradient here) */
            h1 { font-family:'Creepster', cursive; text-align:center; font-size:2.7rem; margin-bottom:8px; letter-spacing:2px; }

            /* Emoji-safe title wrapper */
            .title-wrap{
                display:flex; align-items:center; justify-content:center; gap:14px;
                color: var(--pumpkin);
            }
            .emoji{
                font-family: "Apple Color Emoji","Segoe UI Emoji","Noto Color Emoji",sans-serif;
                font-size: 2.2rem; line-height: 1; filter: drop-shadow(0 0 4px rgba(0,0,0,.25));
            }
            .emoji.left{ color:#c77d3b; }  /* pumpkin-ish */
            .emoji.right{ color:#744b7c; } /* ghost-ish (purple tint) */

            /* Gradient only for the TEXT span */
            @keyframes gradientText { 0% { background-position: 0% 50% } 50% { background-position: 100% 50% } 100% { background-position: 0% 50% } }
            .title-text {
                color: transparent;
                background: linear-gradient(90deg, #c77d3b, #744b7c, #c2b8a3, #a76430);
                background-size: 300% 300%;
                -webkit-background-clip: text; background-clip: text;
                animation: gradientText 6s ease-in-out infinite;
                text-shadow: none; /* keep emoji shadows independent */
            }

            h2 { font-family:'Eater', cursive; text-align:center; color:var(--plum); text-shadow:0 0 6px rgba(90,61,94,0.35); font-size:1.45rem; }
            h3 { font-family:'Nosifer', cursive; color:var(--pumpkin); text-shadow:0 0 6px rgba(199,125,59,0.30); font-size:1.2rem; text-align:center; margin-bottom:14px; }

            /* Button sheen + pulse */
            .stButton>button {
                position: relative; overflow: hidden;
                font-family: 'Creepster', cursive; font-size: 1.05rem; color: #1a120b;
                background: linear-gradient(180deg, #d08a4e, #c77d3b);
                border: 1px solid rgba(199,125,59,0.55);
                border-radius: 10px; padding: 10px 18px;
                transition: transform .06s ease, box-shadow .2s ease, background .2s ease;
                box-shadow: 0 4px 0 #8f5b2a; animation: flicker 6s ease-in-out infinite;
            }
            .stButton>button::after{ content:""; position:absolute; top:0; left:-120%; width:120%; height:100%; background: linear-gradient(90deg, transparent, rgba(255,255,255,.18), transparent); transform: skewX(-20deg); transition: left .5s ease; }
            .stButton>button:hover::after{ left:120%; }
            .stButton>button:hover { background: linear-gradient(180deg, #a87455, #a76430); border-color: rgba(167,100,48,0.6); transform: translateY(1px); box-shadow: 0 3px 0 #6e4621; color: #efe9df !important; }
            .stButton>button:active { transform: translateY(2px); box-shadow: 0 1px 0 #56381b; }

            /* Code block */
            [data-testid="stCodeBlock"] { position: relative; border: 1px solid var(--glass-strong); background: rgba(20,16,22,0.85); border-radius: 8px; box-shadow: inset 0 0 24px rgba(255,255,255,0.015); margin-top: 8px; animation: pulse 5s ease-in-out infinite; }
            [data-testid="stCodeBlock"]::before{ content:""; position:absolute; inset:0; pointer-events:none; background: repeating-linear-gradient(0deg, rgba(255,255,255,.03) 0px, rgba(255,255,255,.03) 1px, transparent 2px, transparent 3px); opacity:.15; }
            [data-testid="stCodeBlock"] code { color: #d6a567; font-family: 'Special Elite', cursive; font-size: 1rem; }

            /* Metrics */
            [data-testid="stMetric"]{ background: linear-gradient(180deg, rgba(22,18,24,0.75), rgba(16,14,18,0.75)); border: 1px solid var(--glass-strong); border-radius: 10px; padding:.8rem; box-shadow: 0 6px 18px rgba(0,0,0,0.28); transition: transform .15s ease; }
            [data-testid="stMetric"]:hover{ transform: translateY(-2px) }
            [data-testid="stMetricLabel"]{ color: var(--bone-dim); font-family:'Eater', cursive; font-size:.8rem; text-transform:uppercase; letter-spacing:.5px; }
            [data-testid="stMetricValue"]{ color: var(--pumpkin); font-size:1.6rem; font-family:'Creepster', cursive; text-shadow:0 0 4px rgba(199,125,59,0.25); }

            /* Inputs & radios */
            .stNumberInput label { font-family:'Eater', cursive; color: var(--pumpkin) !important; font-size:.95rem; text-transform:uppercase; text-shadow:0 0 4px rgba(199,125,59,0.25) }
            .stNumberInput>div>div>input{ background: rgba(22,18,24,0.85); border: 1px solid var(--line); color: #d0b691; border-radius: 8px; font-family:'Special Elite', cursive; font-size:.98rem; }
            [data-testid="stRadio"] label p { color: var(--bone); font-size:.9rem }
            [data-testid="stRadio"] label[aria-checked="true"] p { color: var(--pumpkin) !important; font-family:'Eater', cursive; font-weight:600 }

            /* Expanders */
            [data-testid="stExpander"]{ border:1px solid var(--glass-strong); border-radius:8px; background: rgba(20,16,22,0.85) }
            [data-testid="stExpander"] summary{ background:rgba(20,16,22,0.9) !important; color:var(--pumpkin); font-family:'Eater', cursive; font-size:.9rem }

            /* Alerts */
            [data-testid="stAlert"]{ border-radius:8px; font-family:'Special Elite', cursive; font-size:.92rem }
            [data-testid="stInfo"]{ background: rgba(199,125,59,0.10); border:1px solid rgba(199,125,59,0.35); color: var(--pumpkin) !important }
            [data-testid="stWarning"]{ background: rgba(116,75,124,0.12); border:1px solid rgba(116,75,124,0.35); color: var(--plum) !important }
            [data-testid="stError"]{ background: rgba(180,50,60,0.10); border:1px solid rgba(180,50,60,0.35); color:#b63c3c !important }

            /* Feedback banners with motion */
            .game-feedback{ font-family:'Creepster', cursive; font-size:1.9rem; text-align:center; padding:16px; margin-top:16px; border-radius:10px }
            .game-feedback.correct{ color:var(--pumpkin); background:linear-gradient(135deg, rgba(199,125,59,0.18), rgba(167,100,48,0.14)); border:1px solid rgba(199,125,59,0.35); animation: pulse 2.4s ease-in-out 2 }
            .game-feedback.incorrect{ color:#b06363; background:linear-gradient(135deg, rgba(176,66,66,0.14), rgba(120,40,40,0.12)); border:1px solid rgba(176,66,66,0.32); animation: shake .45s ease-out 1 }

            .game-over-screen{ text-align:center; padding:36px; border:1px dashed var(--glass-strong); background:linear-gradient(135deg, rgba(50,22,28,0.18), rgba(28,18,28,0.18)); border-radius:12px; box-shadow:0 10px 28px rgba(0,0,0,0.35); margin-top:36px }
            .game-over-screen h1{ font-size:2.4rem; color:#b63c3c; text-shadow:0 0 8px rgba(182,60,60,0.3); margin-bottom:18px; font-family:'Nosifer', cursive }

            .level-change-banner{ font-family:'Creepster', cursive; font-size:1.1rem; text-align:center; padding:8px; margin-top:12px; border-radius:8px }
            .level-change-banner.up{ color:var(--pumpkin); background:rgba(199,125,59,0.14); border:1px solid rgba(199,125,59,0.35) }
            .level-change-banner.down{ color:var(--plum); background:rgba(116,75,124,0.12); border:1px solid rgba(116,75,124,0.35) }

            .dim-caption{ color: var(--bone-dim); font-size:.9rem }

            /* Typewriter + flicker for subtitle */
            @keyframes typeGlow { from { width: 0 } to { width: 100% } }
            @keyframes blink { 0%, 100% { border-color: transparent } 50% { border-color: #c77d3b } }
            .typewriter {
              overflow: hidden; white-space: nowrap;
              border-right: 3px solid #c77d3b;
              animation: typeGlow 4s steps(40) 0.8s 1 both, blink 0.75s step-end infinite;
              display: inline-block;
            }
            @keyframes subtleFlicker {
                0%, 19%, 21%, 23%, 25%, 54%, 56%, 100% { opacity: 1; text-shadow: 0 0 6px rgba(199,125,59,0.35); }
                20%, 24%, 55% { opacity: .5; text-shadow: none; }
            }
            .flicker-text { animation: subtleFlicker 3s infinite; }

            /* Floaty letters option (used later) */
            @keyframes floatLetters { 0%,100% { transform: translateY(0) } 50% { transform: translateY(-5px) } }
            .floaty span { display: inline-block; animation: floatLetters 3s ease-in-out infinite; }
            .floaty span:nth-child(odd) { animation-delay: .2s }
            .floaty span:nth-child(even){ animation-delay: .5s }
        </style>
    """, unsafe_allow_html=True)

def render_ambient_layers():
    """Adds fog, scanlines and multiple moving bats as overlays."""
    st.markdown(
        """
        <div class="fx-scanlines"></div>
        <div class="fx-fog"></div>
        <div class="bats">
            <span class="bat">🦇</span>
            <span class="bat">🦇</span>
            <span class="bat">🦇</span>
            <span class="bat">🦇</span>
            <span class="bat">🦇</span>
            <span class="bat">🦇</span>
        </div>
        """,
        unsafe_allow_html=True
    )

def render_title():
    """Header with emoji-safe gradient text."""
    st.markdown(
        """
        <h1 class="title-wrap">
            <span class="emoji left">🎃</span>
            <span class="title-text">HAUNTED MATRIX</span>
            <span class="emoji right">👻</span>
        </h1>
        """,
        unsafe_allow_html=True
    )

def render_matrix(matrix: np.ndarray) -> None:
    st.markdown(
        f"<p style='color: var(--pumpkin); font-family: \"Eater\", cursive; font-size: 1rem; text-shadow: 0 0 4px rgba(199,125,59,0.25);'>CURSED DIMENSIONS: {matrix.shape[0]}x{matrix.shape[1]}</p>",
        unsafe_allow_html=True
    )
    matrix_str = format_matrix_for_display(matrix)
    st.code(matrix_str, language=None)

def parse_custom_matrix(rows: int, cols: int, editor_key: str) -> np.ndarray:
    stored = st.session_state.get(editor_key)
    if stored is None or stored.shape != (rows, cols):
        df_metrix = [[1, 3, 10], [2, 6, 20], [3, 9, 30]]
        initial_df = pd.DataFrame(df_metrix)
    else:
        initial_df = pd.DataFrame(stored)

    edited_df = st.data_editor(
        initial_df,
        key=f"{editor_key}_{rows}_{cols}",
        use_container_width=True,
        num_rows="dynamic",
    )

    arr = edited_df.astype(int).to_numpy()
    st.session_state[editor_key] = arr
    return arr

def start_new_game() -> None:
    st.session_state.game_state = "PLAYING"
    st.session_state.lives = STARTING_LIVES
    st.session_state.score = 0
    st.session_state.current_streak = 0
    st.session_state.difficulty_level = 0
    st.session_state.consecutive_correct = 0
    st.session_state.consecutive_wrong = 0
    st.session_state.matrix = random_matrix(st.session_state.difficulty_level)
    st.session_state.result = None
    st.session_state.feedback_message = ""
    st.session_state.level_up_message = ""
    st.session_state.level_down_message = ""

def generate_new_question() -> None:
    st.session_state.matrix = random_matrix(st.session_state.difficulty_level)
    st.session_state.result = None
    st.session_state.feedback_message = ""
    st.session_state.level_up_message = ""
    st.session_state.level_down_message = ""

def _spanify(text: str) -> str:
    """Wrap each character in <span> for floaty effect (preserve spaces)."""
    return "".join([f"<span>{c}</span>" if c != " " else "<span>&nbsp;</span>" for c in text])

def main() -> None:
    st.set_page_config(page_title="HAUNTED MATRIX", page_icon="🎃", layout="wide")
    initialize_session_state()
    apply_custom_styles()
    render_ambient_layers()

    # Title (emoji-safe gradient text)
    render_title()

    # Subtitle: typewriter line + flicker line
    st.markdown(
        "<p class='typewriter' style='text-align:center; color: var(--bone); font-family:\"Nosifer\", cursive; font-size:1rem;'>SOLVE THE CURSE OR BE DOOMED</p>",
        unsafe_allow_html=True
    )
    st.markdown(
        "<p class='flicker-text' style='text-align:center; color: var(--plum); font-family:\"Eater\", cursive; font-size:.95rem; margin-top:2px;'>The crypt mutters: rank + nullity = columns...</p>",
        unsafe_allow_html=True
    )

    # --- Game Start Screen ---
    if st.session_state.game_state == "START":
        st.markdown("<div class='game-board' style='text-align: center;'>", unsafe_allow_html=True)
        title_text = "🕷️ ENTER IF YOU DARE 🕷️"
        st.markdown(f"<h2 class='floaty'>{_spanify(title_text)}</h2>", unsafe_allow_html=True)

        st.markdown("<p class='dim-caption' style='margin-bottom: 18px;'>An ancient curse has locked the cryptic matrices. Only the bravest souls can calculate their Rank and Nullity to break free...</p>", unsafe_allow_html=True)
        if st.button("🔮 BEGIN THE RITUAL 🔮", key="start_game_button"):
            start_new_game()
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

        st.sidebar.header("🦇 DARK SETTINGS 🦇")
        st.sidebar.radio(
            "Curse Difficulty",
            ("Dynamic (auto-adjusts)", "Fixed"),
            key="difficulty_mode_start"
        )
        if st.session_state.difficulty_mode_start == "Fixed":
            fixed_level_name = st.sidebar.selectbox(
                "Select Darkness Level",
                options=DIFFICULTY_INDICES.keys(),
                index=st.session_state.difficulty_level
            )
            st.session_state.difficulty_level = DIFFICULTY_INDICES[fixed_level_name]
        else:
            st.session_state.difficulty_level = 0

    # --- Game Over Screen ---
    elif st.session_state.game_state == "GAME_OVER":
        st.markdown("<div class='game-over-screen'>", unsafe_allow_html=True)
        st.markdown("<h1>💀 CURSED FOREVER 💀</h1>", unsafe_allow_html=True)
        st.markdown(f"<p>FINAL HAUNTING SCORE: {st.session_state.score}</p>", unsafe_allow_html=True)
        st.markdown(f"<p>LONGEST SURVIVAL STREAK: {st.session_state.current_streak}</p>", unsafe_allow_html=True)
        st.markdown("<p class='dim-caption'>The spirits have claimed your soul... Try again if you dare!</p>", unsafe_allow_html=True)
        if st.button("🕯️ RESURRECT 🕯️", key="restart_game_button_go"):
            start_new_game()
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    # --- Playing Game State ---
    elif st.session_state.game_state == "PLAYING":

        st.sidebar.header("🧛 SPIRIT TRACKER 🧛")
        st.sidebar.metric("SOULS COLLECTED", st.session_state.score)
        st.sidebar.metric("LIVES REMAINING", f"❤️ {st.session_state.lives}")
        st.sidebar.metric("SURVIVAL STREAK", st.session_state.current_streak)
        st.sidebar.metric("DARKNESS LEVEL", DIFFICULTY_NAMES[st.session_state.difficulty_level])

        st.sidebar.divider()
        st.sidebar.header("🕸️ CURSE GENERATOR 🕸️")

        mode = st.sidebar.radio("Spell Source", ("Random", "Custom"), key="matrix_source_playing")

        if mode == "Random":
            if st.sidebar.button("🎃 NEW CURSE 🎃", key="generate_random_matrix"):
                generate_new_question()
                st.rerun()
        else:
            rows = st.sidebar.number_input("Rows", min_value=1, max_value=8, value=3, step=1, key="custom_rows")
            cols = st.sidebar.number_input("Columns", min_value=1, max_value=8, value=3, step=1, key="custom_cols")
            st.sidebar.info("Summon your own cursed matrix...")
            st.session_state.matrix = parse_custom_matrix(rows, cols, "custom_matrix_playing")
            st.session_state.consecutive_correct = 0
            st.session_state.consecutive_wrong = 0
            st.session_state.current_streak = 0
            st.session_state.difficulty_level = 0
            if st.sidebar.button("👻 CAST CUSTOM SPELL 👻", key="load_custom_matrix"):
                generate_new_question()
                st.rerun()

        st.markdown("<div class='game-board'>", unsafe_allow_html=True)
        st.markdown("<h3>☠️ THE CURSED MATRIX ☠️</h3>", unsafe_allow_html=True)
        matrix = st.session_state.matrix
        render_matrix(matrix)
        st.markdown("</div>", unsafe_allow_html=True)

        if st.session_state.level_up_message:
            st.markdown(f"<div class='level-change-banner up'>{st.session_state.pop('level_up_message')}</div>", unsafe_allow_html=True)
        if st.session_state.level_down_message:
            st.markdown(f"<div class='level-change-banner down'>{st.session_state.pop('level_down_message')}</div>", unsafe_allow_html=True)

        st.markdown("<div class='game-board'>", unsafe_allow_html=True)
        st.markdown("<h3>🔮 BREAK THE SPELL 🔮</h3>", unsafe_allow_html=True)
        col1, col2 = st.columns(2)
        with col1:
            rank_guess = st.number_input(
                "🧙 Enter Rank",
                min_value=0,
                max_value=int(min(matrix.shape)),
                step=1,
                value=0,
                key="rank_input"
            )
        with col2:
            nullity_guess = st.number_input(
                "🕷️ Enter Nullity",
                min_value=0,
                max_value=int(matrix.shape[1]),
                step=1,
                value=0,
                key="nullity_input"
            )

        if st.button("⚡ CAST SOLUTION ⚡", key="check_guess_button"):
            true_rank, true_nullity = calculate_rank_nullity(matrix)
            is_correct = (rank_guess == true_rank and nullity_guess == true_nullity)

            if is_correct:
                st.session_state.feedback_message = "<div class='game-feedback correct'>🎃 CURSE BROKEN! (+{} souls)</div>".format(
                    SCORE_PER_CORRECT + st.session_state.current_streak * STREAK_BONUS_MULTIPLIER
                )
                st.session_state.score += SCORE_PER_CORRECT + st.session_state.current_streak * STREAK_BONUS_MULTIPLIER
                st.session_state.current_streak += 1

                if st.session_state.difficulty_mode == "Dynamic (auto-adjusts)":
                    st.session_state.consecutive_correct += 1
                    st.session_state.consecutive_wrong = 0
                    if st.session_state.difficulty_level < (len(DIFFICULTY_NAMES) - 1):
                        st.session_state.difficulty_level += 1
                        new_level_name = DIFFICULTY_NAMES[st.session_state.difficulty_level]
                        st.session_state.level_up_message = f"🌙 DARKNESS RISES: {new_level_name}!"
                        st.balloons()
            else:
                st.session_state.feedback_message = "<div class='game-feedback incorrect'>💀 THE CURSE DEEPENS! (-1 Life)</div>"
                st.session_state.lives -= 1
                st.session_state.current_streak = 0

                if st.session_state.difficulty_mode == "Dynamic (auto-adjusts)":
                    st.session_state.consecutive_wrong += 1
                    st.session_state.consecutive_correct = 0
                    if st.session_state.consecutive_wrong >= 2 and st.session_state.difficulty_level > 0:
                        st.session_state.difficulty_level -= 1
                        st.session_state.consecutive_wrong = 0
                        new_level_name = DIFFICULTY_NAMES[st.session_state.difficulty_level]
                        st.session_state.level_down_message = f"🕯️ DARKNESS FADES: {new_level_name}."

            st.session_state.result = {
                "guess_rank": rank_guess, "guess_nullity": nullity_guess,
                "true_rank": true_rank, "true_nullity": true_nullity,
                "ncols": matrix.shape[1], "is_correct": is_correct
            }

            if st.session_state.lives <= 0:
                st.session_state.game_state = "GAME_OVER"
            st.rerun()

        st.markdown("</div>", unsafe_allow_html=True)

        if st.session_state.feedback_message:
            st.markdown(st.session_state.feedback_message, unsafe_allow_html=True)
            st.markdown("<p class='dim-caption' style='text-align: center;'>[🦇 bat_screech.mp3 🦇]</p>", unsafe_allow_html=True)

        result = st.session_state.result
        if result:
            st.write("---")
            st.markdown("<div class='game-board'>", unsafe_allow_html=True)
            sec = "🕸️ SPIRIT REVEAL 🕸️"
            st.markdown(f"<h3 class='floaty'>{_spanify(sec)}</h3>", unsafe_allow_html=True)

            cols = st.columns(2)
            with cols[0]:
                st.metric("Your Rank Guess", result["guess_rank"])
                st.metric("Your Nullity Guess", result["guess_nullity"])
            with cols[1]:
                st.metric("True Rank", result["true_rank"])
                st.metric("True Nullity", result["true_nullity"])

            if not (result["guess_rank"] + result["guess_nullity"] == result["ncols"]):
                st.warning(
                    f"⚠️ Curse Inconsistency: Rank + Nullity must equal Columns ({result['ncols']})."
                )

            with st.expander("📜 ANCIENT SPELL BOOK (RREF)", expanded=False):
                _, pivot_cols, steps = rref_with_steps(matrix)
                st.markdown(
                    f"<p style='color: var(--pumpkin); font-family: \"Special Elite\", cursive;'><b>THE TRUTH:</b> rank(A) = {result['true_rank']}, nullity(A) = {result['true_nullity']}</p>",
                    unsafe_allow_html=True
                )
                st.text("\n".join(steps))
                st.info(
                    "\n".join(
                        [
                            "📖 Ancient Wisdom: Number of pivot columns = Rank.",
                            f"🔍 Discovery: #pivots = {len(pivot_cols)} ⇒ rank(A) = {result['true_rank']}.",
                            "✨ Sacred Law: Rank–Nullity Theorem: rank(A) + nullity(A) = Total Columns.",
                            f"🧮 Calculation: nullity(A) = {result['ncols']} - {result['true_rank']} = {result['true_nullity']}.",
                        ]
                    )
                )
            st.markdown("</div>", unsafe_allow_html=True)

            if st.session_state.game_state == "PLAYING" and st.button("🌙 NEXT CURSE 🌙", key="next_question_button"):
                generate_new_question()
                st.rerun()
                st.markdown("<p class='dim-caption' style='text-align: center;'>[🎃 spell_cast.wav 🎃]</p>", unsafe_allow_html=True)


if __name__ == "__main__":
    main()
