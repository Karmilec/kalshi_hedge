"""
Kalshi Pro Dashboard - CarbonCopy Style
========================================
A sleek, professional trader terminal for Kalshi prediction markets.
Styled after CarbonCopy.inc with dark mode dominant design.
"""

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import time
import sys
import os

# Add vibe directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'vibe'))

from vibe.data_loader import KalshiDataLoader
from vibe.analyzer import MarketAnalyzer

# Page config - MUST be first Streamlit command
st.set_page_config(
    page_title="Kalshi Pro Terminal",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =============================================================================
# CUSTOM CSS - CarbonCopy Dark Theme
# =============================================================================
CUSTOM_CSS = """
<style>
    /* Import Inter font */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    
    /* Root variables */
    :root {
        --bg-primary: #0f172a;
        --bg-secondary: #1e293b;
        --bg-tertiary: #334155;
        --text-primary: #ffffff;
        --text-secondary: #94a3b8;
        --text-muted: #64748b;
        --accent-blue: #3b82f6;
        --accent-blue-hover: #2563eb;
        --success: #22c55e;
        --warning: #eab308;
        --danger: #ef4444;
        --border: #334155;
    }
    
    /* Global styles */
    .stApp {
        background-color: var(--bg-primary) !important;
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
    }
    
    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    /* Sidebar styling */
    [data-testid="stSidebar"] {
        background-color: var(--bg-secondary) !important;
        border-right: 1px solid var(--border) !important;
    }
    
    [data-testid="stSidebar"] .stMarkdown {
        color: var(--text-primary) !important;
    }
    
    [data-testid="stSidebar"] label {
        color: var(--text-secondary) !important;
    }
    
    /* Main content area */
    .main .block-container {
        padding-top: 2rem !important;
        padding-bottom: 2rem !important;
        max-width: 100% !important;
    }
    
    /* Headers */
    h1, h2, h3, h4, h5, h6 {
        color: var(--text-primary) !important;
        font-weight: 600 !important;
    }
    
    /* Text */
    p, span, label, .stMarkdown {
        color: var(--text-secondary) !important;
    }
    
    /* Cards/Containers */
    .card {
        background-color: var(--bg-secondary);
        border-radius: 12px;
        padding: 1.5rem;
        border: 1px solid var(--border);
        margin-bottom: 1rem;
    }
    
    /* Metrics */
    [data-testid="stMetricValue"] {
        color: var(--text-primary) !important;
        font-size: 1.75rem !important;
        font-weight: 600 !important;
    }
    
    [data-testid="stMetricLabel"] {
        color: var(--text-secondary) !important;
        font-size: 0.875rem !important;
        text-transform: uppercase !important;
        letter-spacing: 0.05em !important;
    }
    
    /* Dataframe styling */
    .stDataFrame {
        border-radius: 8px !important;
        overflow: hidden !important;
    }
    
    [data-testid="stDataFrame"] > div {
        background-color: var(--bg-secondary) !important;
        border-radius: 8px !important;
    }
    
    /* Buttons */
    .stButton > button {
        background-color: var(--accent-blue) !important;
        color: white !important;
        border: none !important;
        border-radius: 8px !important;
        padding: 0.5rem 1.5rem !important;
        font-weight: 500 !important;
        transition: all 0.2s ease !important;
    }
    
    .stButton > button:hover {
        background-color: var(--accent-blue-hover) !important;
        transform: translateY(-1px) !important;
    }
    
    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {
        background-color: var(--bg-secondary) !important;
        border-radius: 8px !important;
        padding: 0.25rem !important;
        gap: 0.25rem !important;
    }
    
    .stTabs [data-baseweb="tab"] {
        background-color: transparent !important;
        color: var(--text-secondary) !important;
        border-radius: 6px !important;
        padding: 0.5rem 1rem !important;
    }
    
    .stTabs [aria-selected="true"] {
        background-color: var(--accent-blue) !important;
        color: white !important;
    }
    
    /* Input fields */
    .stTextInput > div > div > input,
    .stNumberInput > div > div > input,
    .stSelectbox > div > div {
        background-color: var(--bg-tertiary) !important;
        color: var(--text-primary) !important;
        border: 1px solid var(--border) !important;
        border-radius: 8px !important;
    }
    
    /* Sliders */
    .stSlider > div > div {
        background-color: var(--bg-tertiary) !important;
    }
    
    /* Expanders */
    .streamlit-expanderHeader {
        background-color: var(--bg-secondary) !important;
        color: var(--text-primary) !important;
        border-radius: 8px !important;
    }
    
    /* Success/Error messages */
    .stSuccess {
        background-color: rgba(34, 197, 94, 0.1) !important;
        border: 1px solid var(--success) !important;
        color: var(--success) !important;
    }
    
    .stError {
        background-color: rgba(239, 68, 68, 0.1) !important;
        border: 1px solid var(--danger) !important;
    }
    
    /* Badge styles */
    .badge {
        display: inline-block;
        padding: 0.25rem 0.75rem;
        border-radius: 9999px;
        font-size: 0.75rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    
    .badge-green {
        background-color: rgba(34, 197, 94, 0.15);
        color: #22c55e;
        border: 1px solid rgba(34, 197, 94, 0.3);
    }
    
    .badge-yellow {
        background-color: rgba(234, 179, 8, 0.15);
        color: #eab308;
        border: 1px solid rgba(234, 179, 8, 0.3);
    }
    
    .badge-red {
        background-color: rgba(239, 68, 68, 0.15);
        color: #ef4444;
        border: 1px solid rgba(239, 68, 68, 0.3);
    }
    
    /* Top bar */
    .top-bar {
        background-color: var(--bg-secondary);
        padding: 1rem 1.5rem;
        border-radius: 12px;
        border: 1px solid var(--border);
        margin-bottom: 1.5rem;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    
    /* Logo/Title */
    .logo {
        font-size: 1.5rem;
        font-weight: 700;
        color: var(--text-primary);
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }
    
    .logo-accent {
        color: var(--accent-blue);
    }
    
    /* Stats row */
    .stats-row {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 1rem;
        margin-bottom: 1.5rem;
    }
    
    .stat-card {
        background-color: var(--bg-secondary);
        border: 1px solid var(--border);
        border-radius: 12px;
        padding: 1.25rem;
    }
    
    .stat-value {
        font-size: 1.75rem;
        font-weight: 700;
        color: var(--text-primary);
    }
    
    .stat-label {
        font-size: 0.75rem;
        color: var(--text-muted);
        text-transform: uppercase;
        letter-spacing: 0.1em;
        margin-top: 0.25rem;
    }
    
    /* Table enhancements */
    .data-table {
        width: 100%;
        border-collapse: separate;
        border-spacing: 0;
    }
    
    .data-table th {
        background-color: var(--bg-tertiary);
        color: var(--text-secondary);
        font-size: 0.75rem;
        text-transform: uppercase;
        letter-spacing: 0.1em;
        padding: 1rem;
        text-align: left;
        border-bottom: 1px solid var(--border);
    }
    
    .data-table td {
        padding: 1rem;
        color: var(--text-primary);
        border-bottom: 1px solid var(--border);
    }
    
    .data-table tr:hover td {
        background-color: rgba(59, 130, 246, 0.05);
    }
    
    /* Refresh indicator */
    .refresh-indicator {
        display: flex;
        align-items: center;
        gap: 0.5rem;
        color: var(--text-muted);
        font-size: 0.875rem;
    }
    
    .refresh-dot {
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background-color: var(--success);
        animation: pulse 2s infinite;
    }
    
    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.5; }
    }
</style>
"""

# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def get_liq_badge(risk: str) -> str:
    """Generate HTML badge for liquidity risk."""
    colors = {
        'GREEN': 'badge-green',
        'YELLOW': 'badge-yellow', 
        'RED': 'badge-red'
    }
    css_class = colors.get(risk, 'badge-red')
    return f'<span class="badge {css_class}">{risk}</span>'


def format_currency(value: float) -> str:
    """Format number as currency."""
    if value >= 1_000_000:
        return f"${value/1_000_000:.1f}M"
    elif value >= 1_000:
        return f"${value/1_000:.1f}K"
    else:
        return f"${value:.0f}"


def format_probability(value: float) -> str:
    """Format probability as percentage."""
    return f"{value:.1f}%"


def calculate_liq_risk(volume: float) -> str:
    """Calculate liquidity risk based on volume."""
    if volume >= 5_000_000:
        return 'GREEN'
    elif volume >= 1_000_000:
        return 'YELLOW'
    else:
        return 'RED'


# =============================================================================
# SESSION STATE INITIALIZATION
# =============================================================================

def init_session_state():
    """Initialize session state variables."""
    if 'data_loader' not in st.session_state:
        st.session_state.data_loader = KalshiDataLoader()
    
    if 'analyzer' not in st.session_state:
        st.session_state.analyzer = MarketAnalyzer()
    
    if 'markets_df' not in st.session_state:
        st.session_state.markets_df = pd.DataFrame()
    
    if 'last_refresh' not in st.session_state:
        st.session_state.last_refresh = None
    
    if 'auto_refresh' not in st.session_state:
        st.session_state.auto_refresh = True


# =============================================================================
# DATA LOADING
# =============================================================================

def load_markets(force_refresh: bool = False) -> pd.DataFrame:
    """Load market data from API."""
    try:
        df = st.session_state.data_loader.fetch_markets(
            force_refresh=force_refresh,
            limit=500
        )
        
        if not df.empty:
            # Calculate liquidity risk if not present
            if 'liq_risk' not in df.columns:
                df['liq_risk'] = df['volume_24h'].apply(calculate_liq_risk)
            
            st.session_state.markets_df = df
            st.session_state.last_refresh = datetime.now()
        
        return df
    except Exception as e:
        st.error(f"Error loading markets: {e}")
        return pd.DataFrame()


# =============================================================================
# UI COMPONENTS
# =============================================================================

def render_sidebar():
    """Render the sidebar navigation and filters."""
    with st.sidebar:
        # Logo
        st.markdown("""
            <div style="padding: 1rem 0; margin-bottom: 1rem;">
                <div class="logo">
                    <span>📊</span>
                    <span>Kalshi<span class="logo-accent">Pro</span></span>
                </div>
                <p style="color: #64748b; font-size: 0.875rem; margin-top: 0.5rem;">
                    Professional Market Terminal
                </p>
            </div>
        """, unsafe_allow_html=True)
        
        st.markdown("---")
        
        # Navigation
        st.markdown("### Navigation")
        page = st.radio(
            "Select Page",
            ["📈 Markets", "🧮 Hedge Calculator", "🚨 Edge Alerts"],
            label_visibility="collapsed"
        )
        
        st.markdown("---")
        
        # Filters
        st.markdown("### Filters")
        
        # Search
        search_term = st.text_input("🔍 Search Markets", placeholder="Search ticker or title...")
        
        # Volume filter
        vol_filter = st.select_slider(
            "Min Volume",
            options=["All", "$1K", "$10K", "$100K", "$1M", "$5M"],
            value="All"
        )
        
        # Liquidity filter
        liq_filter = st.multiselect(
            "Liquidity Risk",
            ["GREEN", "YELLOW", "RED"],
            default=["GREEN", "YELLOW", "RED"]
        )
        
        st.markdown("---")
        
        # Controls
        st.markdown("### Controls")
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🔄 Refresh", use_container_width=True):
                load_markets(force_refresh=True)
                st.rerun()
        
        with col2:
            auto_refresh = st.checkbox("Auto", value=True)
            st.session_state.auto_refresh = auto_refresh
        
        # Last refresh time
        if st.session_state.last_refresh:
            time_ago = datetime.now() - st.session_state.last_refresh
            mins_ago = int(time_ago.total_seconds() // 60)
            st.markdown(f"""
                <div class="refresh-indicator">
                    <div class="refresh-dot"></div>
                    Updated {mins_ago}m ago
                </div>
            """, unsafe_allow_html=True)
        
        st.markdown("---")
        
        # Stats summary
        if not st.session_state.markets_df.empty:
            df = st.session_state.markets_df
            st.markdown("### Quick Stats")
            st.metric("Total Markets", len(df))
            st.metric("Total Volume", format_currency(df['volume_24h'].sum()))
            
            # Liq breakdown
            if 'liq_risk' in df.columns:
                green_count = len(df[df['liq_risk'] == 'GREEN'])
                st.metric("🟢 High Liquidity", green_count)
    
    return {
        'page': page,
        'search': search_term,
        'vol_filter': vol_filter,
        'liq_filter': liq_filter
    }


def render_top_bar():
    """Render the top bar with search and refresh indicator."""
    col1, col2, col3 = st.columns([2, 1, 1])
    
    with col1:
        st.markdown("""
            <h1 style="margin: 0; font-size: 1.75rem;">
                Market Overview
            </h1>
            <p style="margin: 0; font-size: 0.875rem; color: #64748b;">
                Real-time Kalshi prediction markets data
            </p>
        """, unsafe_allow_html=True)
    
    with col3:
        if st.session_state.last_refresh:
            time_ago = datetime.now() - st.session_state.last_refresh
            mins_ago = int(time_ago.total_seconds() // 60)
            secs_ago = int(time_ago.total_seconds() % 60)
            st.markdown(f"""
                <div style="text-align: right; padding-top: 0.5rem;">
                    <div class="refresh-indicator" style="justify-content: flex-end;">
                        <div class="refresh-dot"></div>
                        <span>Live</span>
                    </div>
                    <p style="color: #64748b; font-size: 0.75rem; margin: 0;">
                        Updated {mins_ago}m {secs_ago}s ago
                    </p>
                </div>
            """, unsafe_allow_html=True)


def render_stats_cards(df: pd.DataFrame):
    """Render the stats cards row."""
    if df.empty:
        return
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            "Total Markets",
            f"{len(df):,}",
            delta=None
        )
    
    with col2:
        total_vol = df['volume_24h'].sum()
        st.metric(
            "24h Volume",
            format_currency(total_vol),
            delta=None
        )
    
    with col3:
        total_oi = df['open_interest'].sum() if 'open_interest' in df.columns else 0
        st.metric(
            "Open Interest",
            format_currency(total_oi),
            delta=None
        )
    
    with col4:
        if 'liq_risk' in df.columns:
            green_pct = len(df[df['liq_risk'] == 'GREEN']) / len(df) * 100
            st.metric(
                "High Liquidity",
                f"{green_pct:.1f}%",
                delta=None
            )


def render_markets_table(df: pd.DataFrame, filters: dict):
    """Render the main markets data table."""
    if df.empty:
        st.info("No market data available. Click Refresh to load data.")
        return
    
    # Apply filters
    filtered_df = df.copy()
    
    # Search filter
    if filters.get('search'):
        search = filters['search'].lower()
        filtered_df = filtered_df[
            filtered_df['ticker'].str.lower().str.contains(search, na=False) |
            filtered_df['title'].str.lower().str.contains(search, na=False)
        ]
    
    # Volume filter
    vol_map = {
        'All': 0,
        '$1K': 1000,
        '$10K': 10000,
        '$100K': 100000,
        '$1M': 1000000,
        '$5M': 5000000
    }
    min_vol = vol_map.get(filters.get('vol_filter', 'All'), 0)
    filtered_df = filtered_df[filtered_df['volume_24h'] >= min_vol]
    
    # Liquidity filter
    if filters.get('liq_filter') and 'liq_risk' in filtered_df.columns:
        filtered_df = filtered_df[filtered_df['liq_risk'].isin(filters['liq_filter'])]
    
    # Sort by volume
    filtered_df = filtered_df.sort_values('volume_24h', ascending=False)
    
    # Prepare display columns
    display_cols = ['ticker', 'title', 'yes_bid', 'yes_ask', 'mid_price', 'volume_24h', 'open_interest', 'liq_risk']
    available_cols = [c for c in display_cols if c in filtered_df.columns]
    
    display_df = filtered_df[available_cols].copy()
    
    # Format columns
    if 'yes_bid' in display_df.columns:
        display_df['yes_bid'] = display_df['yes_bid'].apply(lambda x: f"{x:.0f}¢" if pd.notna(x) else "—")
    if 'yes_ask' in display_df.columns:
        display_df['yes_ask'] = display_df['yes_ask'].apply(lambda x: f"{x:.0f}¢" if pd.notna(x) else "—")
    if 'mid_price' in display_df.columns:
        display_df['implied_prob'] = display_df['mid_price'].apply(lambda x: f"{x:.1f}%" if pd.notna(x) else "—")
        display_df = display_df.drop('mid_price', axis=1)
    if 'volume_24h' in display_df.columns:
        display_df['volume_24h'] = display_df['volume_24h'].apply(format_currency)
    if 'open_interest' in display_df.columns:
        display_df['open_interest'] = display_df['open_interest'].apply(format_currency)
    
    # Rename columns
    display_df.columns = [c.replace('_', ' ').title() for c in display_df.columns]
    
    # Show count
    st.markdown(f"**Showing {len(display_df)} markets**")
    
    # Display table
    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True,
        height=600
    )


def render_hedge_calculator():
    """Render the hedge calculator tab."""
    st.markdown("## 🧮 Hedge Calculator")
    st.markdown("Calculate optimal hedge positions for your Kalshi trades.")
    
    df = st.session_state.markets_df
    
    if df.empty:
        st.info("Load market data first to use the hedge calculator.")
        return
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### Position Details")
        
        # Market selection
        market_options = df['ticker'].tolist()[:50]  # Limit for performance
        selected_ticker = st.selectbox(
            "Select Market",
            market_options,
            key="hedge_calc_market"
        )
        
        # Position details
        side = st.radio("Side", ["YES", "NO"], horizontal=True, key="hedge_calc_side")
        contracts = st.number_input("Contracts", min_value=1, value=100, key="hedge_calc_contracts")
        entry_price = st.number_input("Entry Price (¢)", min_value=1, max_value=99, value=50, key="hedge_calc_entry")
    
    with col2:
        st.markdown("### Position Analysis")
        
        # Calculate position metrics
        cost = contracts * entry_price / 100
        max_profit = contracts * (100 - entry_price) / 100 if side == "YES" else contracts * entry_price / 100
        max_loss = cost
        
        # Delta calculation
        delta = (entry_price / 100) if side == "YES" else -(entry_price / 100)
        
        st.metric("Position Cost", f"${cost:.2f}")
        st.metric("Max Profit", f"${max_profit:.2f}")
        st.metric("Max Loss", f"${max_loss:.2f}")
        st.metric("Delta", f"{delta:.2f}")
        
        # Hedge recommendation
        st.markdown("---")
        st.markdown("### Hedge Recommendation")
        
        hedge_side = "NO" if side == "YES" else "YES"
        hedge_contracts = int(contracts * abs(delta))
        
        st.info(f"""
            **To hedge:** Buy **{hedge_contracts}** {hedge_side} contracts
            
            This will reduce your delta exposure and create a more neutral position.
        """)


def render_edge_alerts():
    """Render the edge alerts tab."""
    st.markdown("## 🚨 Edge Alerts")
    st.markdown("Markets with significant pricing edges identified.")
    
    df = st.session_state.markets_df
    
    if df.empty:
        st.info("Load market data first to view edge alerts.")
        return
    
    # Analyze markets
    try:
        analyses = st.session_state.analyzer.analyze_markets_batch(df)
        
        if not analyses:
            st.info("No significant edges found in current markets.")
            return
        
        # Filter significant edges
        significant = [a for a in analyses if a.get('edge', 0) >= 0.05]
        
        # Sort by edge and liquidity
        liq_priority = {'GREEN': 0, 'YELLOW': 1, 'RED': 2}
        significant.sort(key=lambda x: (liq_priority.get(x.get('liq_risk', 'RED'), 2), -x.get('edge', 0)))
        
        if not significant:
            st.info("No markets with ≥5% edge found.")
            return
        
        st.success(f"Found **{len(significant)}** markets with significant edges (≥5%)")
        
        # Display alerts
        for i, alert in enumerate(significant[:20], 1):
            liq_risk = alert.get('liq_risk', 'RED')
            edge_pct = alert.get('edge', 0) * 100
            
            # Color based on liquidity
            if liq_risk == 'GREEN':
                border_color = "#22c55e"
            elif liq_risk == 'YELLOW':
                border_color = "#eab308"
            else:
                border_color = "#ef4444"
            
            with st.container():
                st.markdown(f"""
                    <div style="
                        background-color: #1e293b;
                        border-left: 4px solid {border_color};
                        border-radius: 8px;
                        padding: 1rem;
                        margin-bottom: 0.75rem;
                    ">
                        <div style="display: flex; justify-content: space-between; align-items: center;">
                            <div>
                                <strong style="color: white; font-size: 1rem;">
                                    {i}. {alert.get('market_title', 'Unknown')[:60]}
                                </strong>
                                <p style="color: #64748b; margin: 0.25rem 0 0 0; font-size: 0.875rem;">
                                    {alert.get('market_id', '')}
                                </p>
                            </div>
                            <div style="text-align: right;">
                                <span style="
                                    color: #22c55e;
                                    font-size: 1.25rem;
                                    font-weight: 700;
                                ">+{edge_pct:.1f}%</span>
                                <p style="color: #64748b; margin: 0; font-size: 0.75rem;">EDGE</p>
                            </div>
                        </div>
                        <div style="margin-top: 0.75rem; display: flex; gap: 1rem;">
                            <span class="badge {'badge-green' if liq_risk == 'GREEN' else 'badge-yellow' if liq_risk == 'YELLOW' else 'badge-red'}">
                                {liq_risk} LIQ
                            </span>
                            <span style="color: #94a3b8; font-size: 0.875rem;">
                                Vol: ${alert.get('volume_dollars', 0):,.0f}
                            </span>
                        </div>
                    </div>
                """, unsafe_allow_html=True)
    
    except Exception as e:
        st.error(f"Error analyzing markets: {e}")


# =============================================================================
# MAIN APP
# =============================================================================

def main():
    """Main application entry point."""
    # Inject custom CSS
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
    
    # Initialize session state
    init_session_state()
    
    # Auto-load data on first run
    if st.session_state.markets_df.empty:
        with st.spinner("Loading market data..."):
            load_markets()
    
    # Render sidebar and get filters
    filters = render_sidebar()
    
    # Main content based on selected page
    if "Markets" in filters['page']:
        render_top_bar()
        st.markdown("---")
        render_stats_cards(st.session_state.markets_df)
        st.markdown("---")
        render_markets_table(st.session_state.markets_df, filters)
    
    elif "Hedge" in filters['page']:
        render_hedge_calculator()
    
    elif "Edge" in filters['page']:
        render_edge_alerts()


if __name__ == "__main__":
    main()
