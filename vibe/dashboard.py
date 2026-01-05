"""
Streamlit Dashboard for Vibe - Kalshi Market Edge Scanner

Provides a live, interactive dashboard for monitoring Kalshi markets,
filtering by category/volume, viewing edge alerts, and managing hedges.
"""

import streamlit as st
import pandas as pd
from datetime import datetime
import time

# Import Vibe modules
from data_loader import KalshiDataLoader
from benchmarks import BenchmarkComparator
from analyzer import MarketAnalyzer
from hedger import DeltaNeutralHedger

# Configure Streamlit page
st.set_page_config(
    page_title="Vibe - Kalshi Edge Scanner",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        margin-bottom: 1rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .edge-alert {
        background-color: #ff4b4b;
        color: white;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .positive-edge {
        background-color: #00cc66;
        color: white;
        padding: 0.5rem;
        border-radius: 0.25rem;
        font-weight: bold;
    }
    .negative-edge {
        background-color: #ff4b4b;
        color: white;
        padding: 0.5rem;
        border-radius: 0.25rem;
        font-weight: bold;
    }
    .low-liquidity {
        background-color: #ffaa00;
        color: white;
        padding: 0.5rem;
        border-radius: 0.25rem;
        font-weight: bold;
    }
    .liq-red {
        background-color: #ff4b4b;
        color: white;
        padding: 0.5rem;
        border-radius: 0.25rem;
        font-weight: bold;
    }
    .liq-yellow {
        background-color: #ffaa00;
        color: white;
        padding: 0.5rem;
        border-radius: 0.25rem;
        font-weight: bold;
    }
    .liq-green {
        background-color: #00cc66;
        color: white;
        padding: 0.5rem;
        border-radius: 0.25rem;
        font-weight: bold;
    }
    .dark-mode .metric-card {
        background-color: #2d2d2d2;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .dark-mode .stDataFrame {
        background-color: #1e1e1e1;
        border-radius: 0.5rem;
    }
</style>
""", unsafe_allow_html=True)


def initialize_session_state():
    """Initialize Streamlit session state variables."""
    # Load API key from environment
    import os
    from dotenv import load_dotenv
    load_dotenv()
    api_key = os.environ.get('KALSHI_API_KEY', '')
    
    if 'data_loader' not in st.session_state:
        st.session_state.data_loader = KalshiDataLoader(api_key=api_key if api_key else None)
    
    if 'analyzer' not in st.session_state:
        st.session_state.analyzer = MarketAnalyzer()
    
    if 'hedger' not in st.session_state:
        st.session_state.hedger = DeltaNeutralHedger()
    
    if 'benchmark_comparator' not in st.session_state:
        st.session_state.benchmark_comparator = BenchmarkComparator()
    
    if 'markets' not in st.session_state:
        st.session_state.markets = pd.DataFrame()
    
    if 'analyses' not in st.session_state:
        st.session_state.analyses = []
    
    if 'last_refresh' not in st.session_state:
        st.session_state.last_refresh = None
    
    if 'auto_refresh' not in st.session_state:
        st.session_state.auto_refresh = True
    
    if 'new_edge_alert' not in st.session_state:
        st.session_state.new_edge_alert = False
    
    if 'dark_mode' not in st.session_state:
        st.session_state.dark_mode = False
    
    # Show API key status
    if not api_key:
        st.warning("⚠️ No API key found. Set KALSHI_API_KEY in .env file or add it to environment variables.")


def render_header():
    """Render dashboard header."""
    st.markdown('<div class="main-header">📊 Vibe - Kalshi Edge Scanner</div>', unsafe_allow_html=True)
    st.markdown("Live prediction market edge detection and analysis")


def render_sidebar():
    """Render sidebar with filters and controls."""
    st.sidebar.header("⚙️ Controls")
    
    # Auto-refresh toggle
    st.sidebar.subheader("🔄 Auto-Refresh")
    st.session_state.auto_refresh = st.sidebar.checkbox(
        "Enable Auto-Refresh (5 min)",
        value=True
    )
    
    # Dark mode toggle
    st.sidebar.subheader("🌙️ Appearance")
    st.session_state.dark_mode = st.sidebar.checkbox("Dark Mode", value=False)
    
    st.sidebar.markdown("---")
    
    # Refresh button
    if st.sidebar.button("🔄 Refresh Markets", use_container_width=True):
        refresh_data()
        st.rerun()
    
    st.sidebar.markdown("---")
    
    # Category filter
    st.sidebar.subheader("📂 Category Filter")
    categories = ["All", "politics", "weather", "economics", "crypto", "ai", "sports"]
    selected_category = st.sidebar.selectbox("Select Category", categories)
    
    # Volume filter
    st.sidebar.subheader("💰 Volume Filter")
    min_volume = st.sidebar.slider(
        "Minimum Volume ($)",
        min_value=0,
        max_value=100000,
        value=0,  # Default to 0 to show all markets initially
        step=1000
    )
    
    # Edge threshold
    st.sidebar.subheader("📈 Edge Threshold")
    edge_threshold = st.sidebar.slider(
        "Minimum Edge (%)",
        min_value=0,
        max_value=20,
        value=5,
        step=1
    )
    
    # Liquidity filter
    st.sidebar.subheader("🌊 Liquidity Filter")
    require_high_liquidity = st.sidebar.checkbox("Require High Liquidity (> $1M)", value=False)
    
    # Notification settings
    st.sidebar.subheader("🔔 Notifications")
    notify_edges = st.sidebar.checkbox("Sound on New +8% Edges (GREEN only)", value=False)
    
    # Cache info
    st.sidebar.markdown("---")
    st.sidebar.subheader("ℹ️ Cache Info")
    cache_info = st.session_state.data_loader.get_cache_info()
    st.sidebar.text(f"Markets cached: {cache_info['market_count']}")
    st.sidebar.text(f"Cache valid: {'Yes' if cache_info['is_valid'] else 'No'}")
    if cache_info['timestamp']:
        st.sidebar.text(f"Last update: {cache_info['timestamp'][:19]}")
    
    return {
        'category': selected_category if selected_category != "All" else None,
        'min_volume': min_volume,  # Already in dollars
        'edge_threshold': edge_threshold / 100.0,  # Convert to decimal
        'require_high_liquidity': require_high_liquidity
    }


def refresh_data():
    """Refresh market data from Kalshi API."""
    with st.spinner("Fetching markets from Kalshi..."):
        try:
            # Get filter settings from session state
            filters = st.session_state.get('filters', {})
            
            # Fetch markets
            category = filters.get('category')
            min_volume = filters.get('min_volume')
            
            markets_df = st.session_state.data_loader.fetch_markets(
                category=category,
                min_volume=min_volume,
                force_refresh=True
            )
            
            st.session_state.markets = markets_df
            st.session_state.last_refresh = datetime.now()
            
            # Analyze markets
            if not markets_df.empty:
                analyses = st.session_state.analyzer.analyze_markets_batch(markets_df)
                st.session_state.analyses = analyses
                
                # Check for new significant edges
                old_edge_count = sum(1 for a in st.session_state.analyses if a.get('is_significant_edge', False))
                new_edge_count = sum(1 for a in analyses if a.get('is_significant_edge', False) and a.get('liq_risk') == 'GREEN')
                
                if new_edge_count > old_edge_count:
                    st.session_state.new_edge_alert = True
                    st.toast(f"🔔 New edge alert: {new_edge_count - old_edge_count} markets with GREEN liquidity", icon="🔔")
            
            st.success(f"Successfully loaded {len(markets_df)} markets")
            
        except Exception as e:
            st.error(f"Error fetching markets: {str(e)}")
            import traceback
            st.error(traceback.format_exc())


def render_metrics():
    """Render key metrics in dashboard."""
    st.subheader("📊 Key Metrics")
    
    analyses = st.session_state.analyses
    
    if not analyses:
        st.info("No market data available. Click 'Refresh Markets' to load data.")
        return
    
    # Calculate metrics
    total_markets = len(analyses)
    significant_edges = sum(1 for a in analyses if a.get('is_significant_edge', False))
    avg_ev = sum(a.get('ev_percentage', 0) for a in analyses) / len(analyses)
    
    # Liquidity risk counts
    liq_red = sum(1 for a in analyses if a.get('liq_risk') == 'RED')
    liq_yellow = sum(1 for a in analyses if a.get('liq_risk') == 'YELLOW')
    liq_green = sum(1 for a in analyses if a.get('liq_risk') == 'GREEN')
    
    # Get recommendations count
    recommendations = {}
    for a in analyses:
        rec = a.get('recommendation', 'UNKNOWN')
        recommendations[rec] = recommendations.get(rec, 0) + 1
    
    # Display metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Markets", total_markets)
    
    with col2:
        st.metric("Significant Edges (≥5%)", significant_edges, delta=f"{significant_edges/total_markets*100:.1f}%")
    
    with col3:
        st.metric("Average EV", f"{avg_ev:.2f}%")
    
    with col4:
        st.metric("Healthy Liquidity (GREEN)", liq_green, delta=f"{liq_green/total_markets*100:.1f}%")
    
    # Liquidity risk breakdown
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown("🔴 **RED Risk**")
        st.metric("Casino Mode", liq_red, delta=f"{liq_red/total_markets*100:.1f}%")
    with col2:
        st.markdown("🟡 **YELLOW Risk**")
        st.metric("Thin Liquidity", liq_yellow, delta=f"{liq_yellow/total_markets*100:.1f}%")
    with col3:
        st.markdown("🟢 **GREEN Risk**")
        st.metric("Healthy Depth", liq_green, delta=f"{liq_green/total_markets*100:.1f}%")
    
    # Recommendation breakdown
    st.markdown("### 📋 Recommendation Breakdown")
    rec_df = pd.DataFrame(
        list(recommendations.items()),
        columns=['Recommendation', 'Count']
    )
    st.dataframe(rec_df, use_container_width=True, hide_index=True)


def render_market_table():
    """Render main market table with filtering."""
    st.subheader("📋 Market Analysis")
    
    analyses = st.session_state.analyses
    
    if not analyses:
        st.info("No market data available. Click 'Refresh Markets' to load data.")
        return
    
    # Convert to DataFrame
    df = pd.DataFrame(analyses)
    
    # Select columns to display
    display_columns = [
        'market_title',
        'category',
        'kalshi_price',
        'personal_probability',
        'edge',
        'edge_percentage',
        'ev_percentage',
        'volume_dollars',
        'open_interest_dollars',
        'liq_risk',
        'liq_note',
        'liquidity_level',
        'recommendation',
        'is_significant_edge',
        'is_low_liquidity'
    ]
    
    # Filter columns that exist
    available_columns = [col for col in display_columns if col in df.columns]
    df_display = df[available_columns].copy()
    
    # Format columns
    df_display['kalshi_price'] = df_display['kalshi_price'].apply(lambda x: f"{x:.0f}¢")
    df_display['personal_probability'] = df_display['personal_probability'].apply(lambda x: f"{x*100:.1f}%")
    df_display['edge'] = df_display['edge'].apply(lambda x: f"{x*100:+.1f}%")
    df_display['edge_percentage'] = df_display['edge_percentage'].apply(lambda x: f"{x:+.1f}%")
    df_display['ev_percentage'] = df_display['ev_percentage'].apply(lambda x: f"{x:+.2f}%")
    df_display['volume_dollars'] = df_display['volume_dollars'].apply(lambda x: f"${x:,.0f}")
    if 'open_interest_dollars' in df_display.columns:
        df_display['open_interest_dollars'] = df_display['open_interest_dollars'].apply(lambda x: f"${x:,.0f}")
    
    # Apply filters
    filters = st.session_state.get('filters', {})
    
    # Filter by edge threshold
    edge_threshold = filters.get('edge_threshold', 0.05)
    df_filtered = df_display[df['edge'] >= edge_threshold].copy()
    
    # Filter by liquidity
    if filters.get('require_high_liquidity', False):
        df_filtered = df_filtered[~df['is_low_liquidity']].copy()
    
    # Sort: high-edge + green liq first, then by edge descending
    if 'liq_risk' in df_filtered.columns:
        # Create sort priority: GREEN=0, YELLOW=1, RED=2
        liq_priority = {'GREEN': 0, 'YELLOW': 1, 'RED': 2}
        df_filtered['_liq_priority'] = df_filtered['liq_risk'].map(liq_priority)
        df_filtered = df_filtered.sort_values(['_liq_priority', 'edge'], ascending=[True, False])
        df_filtered = df_filtered.drop('_liq_priority', axis=1)
    else:
        df_filtered = df_filtered.sort_values('edge', ascending=False)
    
    # Display table with color-coded rows
    st.dataframe(
        df_filtered,
        use_container_width=True,
        hide_index=True,
        column_config={
            'market_title': st.column_config.TextColumn('Market Title', width='large'),
            'category': st.column_config.TextColumn('Category', width='small'),
            'kalshi_price': st.column_config.TextColumn('Kalshi Price', width='small'),
            'personal_probability': st.column_config.TextColumn('Personal Prob', width='small'),
            'edge': st.column_config.TextColumn('Edge', width='small'),
            'edge_percentage': st.column_config.TextColumn('Edge %', width='small'),
            'ev_percentage': st.column_config.TextColumn('EV %', width='small'),
            'volume_dollars': st.column_config.TextColumn('Volume', width='medium'),
            'open_interest_dollars': st.column_config.TextColumn('Open Interest', width='medium'),
            'liq_risk': st.column_config.TextColumn('Liq Risk', width='small'),
            'liq_note': st.column_config.TextColumn('Liquidity Note', width='medium'),
            'liquidity_level': st.column_config.TextColumn('Liquidity', width='small'),
            'recommendation': st.column_config.TextColumn('Recommendation', width='small'),
            'is_significant_edge': st.column_config.CheckboxColumn('Significant Edge', width='small'),
            'is_low_liquidity': st.column_config.CheckboxColumn('Low Liquidity', width='small')
        }
    )
    
    # Export to CSV button
    col1, col2 = st.columns([4, 1])
    with col1:
        csv = df_filtered.to_csv(index=False).encode('utf-8')
        st.download_button(
            "📥 Export to CSV",
            data=csv,
            file_name='vibe_markets.csv',
            mime='text/csv',
            key='download-csv'
        )
    with col2:
        st.caption("Download filtered markets as CSV")


def render_edge_alerts():
    """Render edge alerts section."""
    st.subheader("🚨 Edge Alerts")
    
    analyses = st.session_state.analyses
    
    if not analyses:
        return
    
    # Filter for significant edges
    filters = st.session_state.get('filters', {})
    edge_threshold = filters.get('edge_threshold', 0.05)
    
    significant_edges = [
        a for a in analyses
        if a.get('edge', 0) >= edge_threshold
    ]
    
    if not significant_edges:
        st.info("No significant edges found with current threshold.")
        return
    
    # Sort: high-edge + green liq first
    if 'liq_risk' in significant_edges[0]:
        liq_priority = {'GREEN': 0, 'YELLOW': 1, 'RED': 2}
        significant_edges.sort(key=lambda x: (liq_priority.get(x.get('liq_risk', 'RED'), 2), -x.get('edge', 0)))
    else:
        significant_edges.sort(key=lambda x: x.get('edge', 0), reverse=True)
    
    # Display alerts
    for i, edge in enumerate(significant_edges[:10], 1):
        with st.container():
            col1, col2, col3 = st.columns([3, 2, 1])
            
            with col1:
                st.markdown(f"**{i}. {edge.get('market_title', 'Unknown')}**")
                st.caption(f"Category: {edge.get('category', 'N/A')}")
                
                # Show liquidity risk prominently with color
                liq_risk = edge.get('liq_risk', 'UNKNOWN')
                liq_note = edge.get('liq_note', '')
                
                if liq_risk == 'RED':
                    st.markdown(f"🔴 **{liq_note}**")
                elif liq_risk == 'YELLOW':
                    st.markdown(f"🟡 **{liq_note}**")
                elif liq_risk == 'GREEN':
                    st.markdown(f"🟢 **{liq_note}**")
            
            with col2:
                edge_pct = edge.get('edge_percentage', 0)
                ev_pct = edge.get('ev_percentage', 0)
                st.markdown(f"<div class='positive-edge'>Edge: {edge_pct:+.1f}%</div>", unsafe_allow_html=True)
                st.markdown(f"EV: {ev_pct:+.2f}%")
                
                # Show volume and open interest
                vol = edge.get('volume_dollars', 0)
                oi = edge.get('open_interest_dollars', 0)
                st.caption(f"Vol: ${vol:,.0f} | OI: ${oi:,.0f}")
            
            with col3:
                rec = edge.get('recommendation', 'HOLD')
                st.markdown(f"**{rec}**")
                
                if edge.get('is_low_liquidity', False):
                    st.markdown("<div class='low-liquidity'>⚠️ Low Liquidity</div>", unsafe_allow_html=True)
            
            st.markdown("---")


def render_hedge_section():
    """Render hedge management section."""
    st.subheader("🛡️ Delta-Neutral Hedging")
    
    markets = st.session_state.markets
    
    if markets is None or (isinstance(markets, pd.DataFrame) and markets.empty):
        st.info("No markets available for hedging.")
        return
    
    # Handle both DataFrame and list formats
    if isinstance(markets, pd.DataFrame):
        if markets.empty:
            st.info("No markets available for hedging.")
            return
        markets_list = markets.to_dict('records')
    elif isinstance(markets, list):
        if not markets:
            st.info("No markets available for hedging.")
            return
        markets_list = markets
    else:
        st.info("No markets available for hedging.")
        return
    
    # Position input
    st.markdown("#### Add Position")
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        selected_market = st.selectbox(
            "Select Market",
            options=markets_list,
            format_func=lambda m: m.get('title', 'Unknown')[:50],
            key="hedge_market_select"
        )
    
    with col2:
        side = st.selectbox("Side", ["YES", "NO"], key="hedge_side_select")
    
    with col3:
        size = st.number_input("Size (contracts)", min_value=1, value=10)
    
    with col4:
        if st.button("Add Position"):
            position = {
                'market_id': selected_market.get('market_id', selected_market.get('id', '')),
                'title': selected_market.get('title', ''),
                'side': side,
                'size': size,
                'yes_price': selected_market.get('mid_price', selected_market.get('yes_price', 50)),
                'category': selected_market.get('category', '')
            }
            
            if 'positions' not in st.session_state:
                st.session_state.positions = []
            
            st.session_state.positions.append(position)
            st.success(f"Added position: {selected_market.get('title')[:40]}...")
            st.rerun()
    
    # Display current positions
    if 'positions' in st.session_state and st.session_state.positions:
        st.markdown("#### Current Positions")
        positions_df = pd.DataFrame(st.session_state.positions)
        st.dataframe(positions_df[['title', 'side', 'size', 'yes_price']], use_container_width=True, hide_index=True)
        
        # Calculate portfolio delta
        portfolio_delta = st.session_state.hedger.calculate_portfolio_delta(st.session_state.positions)
        st.metric("Portfolio Delta", f"{portfolio_delta:.2f}")
        
        # Find hedges
        if st.button("Find Hedge Pairs"):
            hedge_pairs = st.session_state.hedger.find_hedge_pairs(
                st.session_state.positions,
                markets_list
            )
            
            if hedge_pairs:
                st.markdown("#### Recommended Hedges")
                for i, hedge in enumerate(hedge_pairs[:5], 1):
                    st.markdown(f"**{i}. {hedge.get('hedge_market_title')}**")
                    st.markdown(f"- Side: {hedge.get('hedge_side')}")
                    st.markdown(f"- Hedge Ratio: {hedge.get('hedge_ratio'):.2f}")
                    st.markdown(f"- Correlation: {hedge.get('correlation_score'):.2f}")
                st.markdown("---")
            else:
                st.info("No suitable hedge pairs found.")
    
    # Create delta-neutral portfolio
    if 'positions' in st.session_state and st.session_state.positions:
        if st.button("Create Delta-Neutral Portfolio"):
            portfolio = st.session_state.hedger.create_delta_neutral_portfolio(
                st.session_state.positions,
                markets_list
            )
            
            st.markdown("#### Delta-Neutral Portfolio")
            report = st.session_state.hedger.generate_hedge_report(portfolio)
            st.text(report)


def render_hedge_calculator():
    """Render hedge calculator section."""
    st.subheader("🧮 Hedge Calculator")
    
    # Get markets
    markets = st.session_state.markets
    if markets is None or (isinstance(markets, pd.DataFrame) and markets.empty):
        st.info("No markets available. Click 'Refresh Markets' to load data.")
        return
    
    # Convert to list if DataFrame
    if isinstance(markets, pd.DataFrame):
        markets_list = markets.to_dict('records')
    else:
        markets_list = markets if isinstance(markets, list) else []
    
    # User inputs
    st.markdown("### Select Position to Hedge")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        selected_market = st.selectbox(
            "Select Market",
            options=markets_list,
            format_func=lambda m: m.get('title', 'Unknown')[:50],
            key="calc_market_select"
        )
    
    with col2:
        current_side = st.selectbox("Current Side", ["YES", "NO"], key="calc_side_select")
    
    with col3:
        current_size = st.number_input("Current Size (contracts)", min_value=1, value=10)
    
    # Calculate current position delta
    current_position = {
        'market_id': selected_market.get('market_id', selected_market.get('id', '')),
        'title': selected_market.get('title', ''),
        'side': current_side,
        'size': current_size,
        'yes_price': selected_market.get('mid_price', selected_market.get('yes_price', 50))
    }
    
    current_delta = st.session_state.hedger.calculate_delta(current_position)
    current_cost = current_size * selected_market.get('mid_price', selected_market.get('yes_price', 50)) / 100.0
    
    st.markdown("### Current Position")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Current Delta", f"{current_delta:.2f}")
    with col2:
        st.metric("Current Cost", f"${current_cost:.2f}")
    with col3:
        st.metric("Current Side", current_side)
    
    st.markdown("---")
    st.markdown("### Calculate Hedge")
    
    # Hedge inputs
    col1, col2 = st.columns(2)
    
    with col1:
        hedge_side = st.selectbox("Hedge Side (Opposite)", ["YES", "NO"])
    
    with col2:
        fees_per_contract = st.number_input("Fees per Contract ($)", min_value=0.0, max_value=1.0, value=0.02, step=0.01)
    
    # Calculate hedge
    hedge_market = selected_market
    hedge_side_opposite = hedge_side  # The side to buy for hedging
    
    hedge_calc = st.session_state.hedger.calculate_hedge_cost(
        current_position,
        hedge_market,
        hedge_side_opposite,
        fees_per_contract
    )
    
    st.markdown("### Hedge Details")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Hedge Side", hedge_side_opposite)
        if hedge_calc.get('is_neutral', False):
            st.success("✅ Delta Neutral!")
        else:
            st.warning(f"Net Delta: {hedge_calc.get('net_delta'):.2f}")
    
    with col2:
        st.metric("Hedge Ratio", f"{hedge_calc.get('hedge_ratio'):.2f}")
        st.caption(f"Buy {hedge_calc.get('hedge_ratio'):.2f} contracts")
    
    with col3:
        st.metric("Total Cost", f"${hedge_calc.get('total_cost_dollars'):.2f}")
        st.caption(f"Hedge: ${hedge_calc.get('hedge_cost_dollars'):.2f} + Fees: ${hedge_calc.get('fees_dollars'):.2f}")
    
    st.markdown("---")
    
    # Simulate merge outcome
    st.markdown("### Simulate Merge Outcome")
    
    # Combine positions
    merged_positions = [current_position, {
        'market_id': hedge_calc.get('hedge_market_id'),
        'title': hedge_calc.get('hedge_market_title'),
        'side': hedge_side_opposite,
        'size': hedge_calc.get('hedge_ratio'),
        'yes_price': hedge_calc.get('hedge_price')
    }]
    
    merge_simulation = st.session_state.hedger.simulate_merge_outcome(merged_positions, fees_per_contract)
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Net Delta", f"{merge_simulation.get('total_delta'):.2f}")
        if merge_simulation.get('is_delta_neutral', False):
            st.success("✅ Delta Neutral!")
        else:
            st.warning("Not Delta Neutral")
    
    with col2:
        st.metric("Merge Payout", f"${merge_simulation.get('merge_payout_dollars'):.2f}")
        st.caption(f"Number of pairs: {merge_simulation.get('number_of_pairs', 0)}")
    
    with col3:
        pnl_color = "normal" if merge_simulation.get('net_pnl_dollars', 0) > 0 else "inverse"
        st.metric("Net P/L", f"${merge_simulation.get('net_pnl_dollars'):.2f}", delta_color=pnl_color)
        st.caption(f"Cost: ${merge_simulation.get('total_cost_dollars'):.2f} + Fees: ${merge_simulation.get('total_fees_dollars'):.2f}")
    
    st.markdown("---")
    st.markdown("### Position Tracker")
    
    # Initialize positions in session state if not exists
    if 'tracker_positions' not in st.session_state:
        st.session_state.tracker_positions = []
    
    # Add current position to tracker
    if st.button("Add to Tracker"):
        st.session_state.tracker_positions.append(current_position)
        st.success(f"Added {current_position['title'][:40]} to tracker")
        st.rerun()
    
    # Display tracked positions
    if st.session_state.tracker_positions:
        st.markdown("#### Tracked Positions")
        tracker_df = st.session_state.hedger.track_positions(st.session_state.tracker_positions)
        st.dataframe(tracker_df, use_container_width=True, hide_index=True)
        
        # Calculate total exposure
        total_exposure = tracker_df['exposure_dollars'].sum()
        st.metric(f"Total Exposure", f"${total_exposure:.2f}")


def render_footer():
    """Render dashboard footer with last refresh time."""
    st.markdown("---")
    st.caption("Data from public Kalshi API. Not financial advice.")


def auto_refresh():
    """Auto-refresh markets every 5 minutes."""
    try:
        filters = st.session_state.get('filters', {})
        refresh_data()
    except Exception as e:
        logger.error(f"Auto-refresh error: {str(e)}")


def main():
    """Main dashboard function."""
    # Initialize session state
    initialize_session_state()
    
    # Render header
    render_header()
    
    # Render sidebar with filters
    filters = render_sidebar()
    st.session_state.filters = filters
    
    # Auto-load data on first run if no markets available
    if st.session_state.markets.empty and st.session_state.last_refresh is None:
        with st.spinner("Loading initial market data..."):
            refresh_data()
    
    # Create main layout
    tab1, tab2, tab3, tab4 = st.tabs(["📊 Overview", "🚨 Edge Alerts", "🛡️ Hedging", "🧮 Hedge Calculator"])
    
    with tab1:
        render_metrics()
        st.markdown("---")
        render_market_table()
    
    with tab2:
        render_edge_alerts()
    
    with tab3:
        render_hedge_section()
    
    with tab4:
        render_hedge_calculator()
    
    # Render footer
    render_footer()
    
    # Auto-refresh if enabled
    if st.session_state.auto_refresh:
        time.sleep(300)  # 5 minutes
        auto_refresh()
        st.rerun()


if __name__ == "__main__":
    main()
