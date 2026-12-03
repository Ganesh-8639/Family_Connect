import html
import streamlit as st


def show_login_animation(user_name="Family Member"):
    """Show a short, professional FamilyConnect welcome animation."""
    safe_name = html.escape(str(user_name))

    st.html(f"""
    <style>
      .fc-welcome-overlay {{
        position: fixed;
        inset: 0;
        z-index: 999999;
        display: flex;
        align-items: center;
        justify-content: center;
        background: radial-gradient(circle at center, rgba(24,61,43,.97), rgba(5,20,15,.98) 72%);
        pointer-events: none;
        animation: fc-overlay-out 3.1s ease forwards;
      }}
      .fc-welcome-content {{
        text-align: center;
        color: #F5EBD8;
        padding: 30px;
        animation: fc-content-in .85s cubic-bezier(.2,.8,.2,1) both;
      }}
      .fc-tree-mark {{
        width: 112px;
        height: 112px;
        margin: 0 auto 22px;
        border: 1px solid rgba(229,196,124,.65);
        border-radius: 50%;
        display: grid;
        place-items: center;
        box-shadow: 0 0 0 0 rgba(229,196,124,.35);
        animation: fc-ring 1.5s ease-out .2s both;
        font-size: 58px;
      }}
      .fc-welcome-title {{
        color: #E5C47C;
        font: 700 clamp(28px,4vw,42px) Georgia,serif;
        letter-spacing: .2px;
        margin: 0 0 10px;
      }}
      .fc-welcome-name {{
        color: #F5EBD8;
        font: 500 17px Arial,sans-serif;
        opacity: 0;
        animation: fc-rise .7s ease .65s forwards;
      }}
      .fc-welcome-caption {{
        color: #B8C9BA;
        font: 11px Arial,sans-serif;
        letter-spacing: 3px;
        margin-top: 18px;
        opacity: 0;
        animation: fc-rise .7s ease .9s forwards;
      }}
      .fc-welcome-line {{
        width: 0;
        height: 2px;
        margin: 20px auto 0;
        background: linear-gradient(90deg,transparent,#E5C47C,transparent);
        animation: fc-line .8s ease .7s forwards;
      }}
      @keyframes fc-content-in {{
        from {{ opacity: 0; transform: translateY(18px) scale(.97); }}
        to {{ opacity: 1; transform: translateY(0) scale(1); }}
      }}
      @keyframes fc-rise {{
        from {{ opacity: 0; transform: translateY(10px); }}
        to {{ opacity: 1; transform: translateY(0); }}
      }}
      @keyframes fc-ring {{
        0% {{ opacity: 0; transform: scale(.72); box-shadow: 0 0 0 0 rgba(229,196,124,.35); }}
        65% {{ opacity: 1; transform: scale(1.05); box-shadow: 0 0 0 16px rgba(229,196,124,0); }}
        100% {{ opacity: 1; transform: scale(1); box-shadow: 0 0 0 0 rgba(229,196,124,0); }}
      }}
      @keyframes fc-line {{ to {{ width: 190px; }} }}
      @keyframes fc-overlay-out {{
        0%, 78% {{ opacity: 1; visibility: visible; }}
        100% {{ opacity: 0; visibility: hidden; }}
      }}
      @media (prefers-reduced-motion: reduce) {{
        .fc-welcome-overlay, .fc-welcome-content, .fc-tree-mark,
        .fc-welcome-name, .fc-welcome-caption, .fc-welcome-line {{
          animation-duration: .01ms !important;
        }}
      }}
    </style>
    <div class="fc-welcome-overlay" aria-hidden="true">
      <div class="fc-welcome-content">
        <div class="fc-tree-mark">🌳</div>
        <div class="fc-welcome-title">Welcome to FamilyConnect</div>
        <div class="fc-welcome-name">Welcome back, {safe_name}</div>
        <div class="fc-welcome-line"></div>
        <div class="fc-welcome-caption">YOUR FAMILY. YOUR STORY.</div>
      </div>
    </div>
    """)
