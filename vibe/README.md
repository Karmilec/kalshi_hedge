# Vibe - Kalshi Market Edge Scanner

A clean, modular Python prediction market edge scanner focused on Kalshi markets. Vibe pulls live markets, filters by category/volume, compares probabilities to external benchmarks, flags +5% EV edges, supports basic delta-neutral hedging, and warns on low-liquidity (<$1M vol) markets.

## Features

- **Live Market Data**: Fetch real-time market data from Kalshi API v2 (authentication required)
- **Smart Filtering**: Filter markets by category, volume, and status
- **Edge Detection**: Identify markets with +5% expected value (EV) edges
- **Benchmark Comparison**: Compare Kalshi prices against external probability sources
- **Liquidity Warnings**: Automatic alerts for low-liquidity markets (<$1M volume)
- **Delta-Neutral Hedging**: Simple hedge pair finding and portfolio optimization
- **Interactive Dashboard**: Real-time Streamlit dashboard with live tables and alerts
- **Reliability**: Rate limiting, error handling, and graceful failures

## Tech Stack

- **requests**: HTTP client for API calls
- **pandas**: Data manipulation and analysis
- **streamlit**: Interactive dashboard UI
- **python-dotenv**: Environment variable management
- **Python 3.7+**: Core runtime

No external pip installs beyond basics - everything you need is in standard library or these common packages.

## Project Structure

```
vibe/
├── __init__.py           # Package initialization
├── data_loader.py        # Fetch markets, cache 5min
├── benchmarks.py         # Placeholder functions for external benchmarks
├── analyzer.py           # Calculate EV, edge detection, liquidity warnings
├── hedger.py             # Delta-neutral merge logic
├── dashboard.py          # Streamlit UI with live table, filters, edge alerts
├── requirements.txt       # Python dependencies
├── .env.example         # Environment variables template
└── README.md             # This file
```

## Installation

### Prerequisites

- Python 3.7 or higher
- pip package manager
- Kalshi account (free) - https://trade.kalshi.com/

### Setup

1. **Clone or download the project**

```bash
cd vibe
```

2. **Install dependencies**

```bash
pip install -r requirements.txt
```

3. **Configure API Key (REQUIRED)**

Get your Kalshi API key from: https://trade.kalshi.com/profile/api-keys

```bash
# Copy example environment file
cp .env.example .env

# Edit .env and add your API key
# KALSHI_API_KEY=your_actual_api_key_here
```

**IMPORTANT**: Kalshi API requires authentication. There is no public endpoint. You must have a valid API key to access market data.

4. **Verify installation**

```bash
python -c "import requests, pandas, streamlit; print('All dependencies installed!')"
```

## Usage

### Running the Dashboard

Start the Streamlit dashboard:

```bash
streamlit run dashboard.py
```

The dashboard will open in your browser at `http://localhost:8501`

### Using Modules Programmatically

#### Fetching Markets

```python
from data_loader import KalshiDataLoader

# Initialize data loader
loader = KalshiDataLoader()

# Fetch open markets
markets = loader.fetch_markets(
    category="politics",
    min_volume=1000000,  # $10,000 in cents
    status="open",
    limit=100
)

print(f"Found {len(markets)} markets")
```

#### Analyzing Markets

```python
from analyzer import MarketAnalyzer

# Initialize analyzer
analyzer = MarketAnalyzer()

# Analyze a single market
market = {
    'id': 'market-123',
    'title': 'Will it rain tomorrow?',
    'category': 'weather',
    'yes_price': 55,  # 55 cents = 55% probability
    'volume': 1500000  # $15,000 volume
}

analysis = analyzer.analyze_market(
    market,
    personal_probability=0.65  # Your estimate: 65%
)

print(f"Edge: {analysis['edge']*100:.1f}%")
print(f"EV: {analysis['ev_percentage']:.2f}%")
print(f"Recommendation: {analysis['recommendation']}")
```

#### Finding Edges

```python
# Analyze multiple markets
analyses = analyzer.analyze_markets_batch(markets)

# Filter for significant edges (>=5%)
edges = analyzer.filter_edges(analyses, min_edge=0.05)

# Get top 10 opportunities
top_opportunities = analyzer.get_top_opportunities(analyses, top_n=10)

print(f"Found {len(edges)} markets with >=5% edge")
```

#### Delta-Neutral Hedging

```python
from hedger import DeltaNeutralHedger

# Initialize hedger
hedger = DeltaNeutralHedger()

# Define position
position = {
    'market_id': 'market-123',
    'title': 'Will it rain tomorrow?',
    'side': 'YES',
    'size': 10,
    'yes_price': 55,
    'category': 'weather'
}

# Calculate delta
delta = hedger.calculate_delta(position)
print(f"Position delta: {delta:.2f}")

# Find hedge pairs
hedge_pairs = hedger.find_hedge_pairs([position], markets)

# Create delta-neutral portfolio
portfolio = hedger.create_delta_neutral_portfolio([position], markets)
print(f"Original delta: {portfolio['original_delta']:.2f}")
print(f"Hedged delta: {portfolio['hedged_delta']:.2f}")
```

#### Using Benchmarks

```python
from benchmarks import BenchmarkComparator

# Initialize comparator
comparator = BenchmarkComparator()

# Compare market to benchmark
comparison = comparator.compare_market_to_benchmark(
    kalshi_market=market,
    benchmark_type='weather',
    benchmark_params={
        'location': 'NYC',
        'event_type': 'rain'
    }
)

print(f"Kalshi price: {comparison['kalshi_price']}")
print(f"Benchmark probability: {comparison['benchmark_probability']}")
print(f"Edge: {comparison['edge']*100:.1f}%")
```

## Dashboard Features

The Streamlit dashboard provides:

### Overview Tab
- **Key Metrics**: Total markets, significant edges, low liquidity warnings, average EV
- **Recommendation Breakdown**: Count of BUY, SELL, HOLD recommendations
- **Market Table**: Sortable, filterable table with all market analyses
- **CSV Export**: Download filtered markets as CSV file

### Edge Alerts Tab
- **Live Alerts**: Real-time alerts for markets with edges >= threshold
- **Detailed Information**: Edge percentage, EV, recommendation, liquidity status
- **Color-coded**: Green for positive edges, orange for low liquidity warnings
- **Sound Notifications**: Optional alerts for new +8% edges with GREEN liquidity

### Hedging Tab
- **Position Management**: Add positions to your portfolio
- **Delta Calculation**: Real-time portfolio delta calculation
- **Hedge Pair Finding**: Automatically find correlated markets for hedging
- **Delta-Neutral Portfolio**: Generate hedge recommendations to neutralize exposure

### Hedge Calculator Tab
- **Hedge Cost Calculator**: Calculate hedge cost and ratio
- **Merge Simulation**: Simulate merge outcomes
- **Position Tracker**: Track multiple positions

## Configuration

### Data Loader Settings

```python
from data_loader import KalshiDataLoader

# Customize cache duration (default: 5 minutes)
loader = KalshiDataLoader(cache_duration_minutes=10)

# Customize retry attempts (default: 3)
loader = KalshiDataLoader(max_retries=5)

# Use API key from environment
loader = KalshiDataLoader(api_key="your_key_here")
```

### Analyzer Settings

```python
from analyzer import MarketAnalyzer

analyzer = MarketAnalyzer()

# Edge threshold (default: 5%)
analyzer.EDGE_THRESHOLD = 0.10  # 10% edge

# Liquidity threshold (default: $1M)
analyzer.LOW_LIQUIDITY_THRESHOLD = 2000000  # $2M
```

## Reliability Features

### Rate Limiting
- Exponential backoff for failed requests
- Automatic retry with increasing delays
- Graceful handling of 429 (rate limit) errors

### Error Handling
- Comprehensive try-catch blocks
- Logging of all errors and warnings
- Fallback to cached data on API failures

### Caching
- 5-minute cache to reduce API calls
- Configurable cache duration
- Cache validity checking

### Graceful Failures
- Returns empty lists on API failures
- Continues operation with partial data
- Clear error messages in dashboard

## Benchmark Sources (Placeholders)

Currently implemented as placeholders that need integration:

- **Weather**: National Weather Service (NWS) API
- **AI**: LMSYS Chatbot Arena scraping
- **Politics**: FiveThirtyEight (538) forecasts
- **Crypto**: CoinGecko API

To integrate a benchmark source, update the corresponding function in [`benchmarks.py`](vibe/benchmarks.py) with actual API calls or web scraping logic.

## API Endpoints

Vibe uses Kalshi Trading API v2:

- **Base URL**: `https://trading-api.kalshi.com/trade-api/v2`
- **Markets**: `/markets`
- **Market Details**: `/markets/{market_id}`

### Authentication (REQUIRED)

**All Kalshi API endpoints require authentication.** You must have a valid API key to access market data.

1. Visit https://trade.kalshi.com/profile/api-keys
2. Log in to your Kalshi account
3. Generate an API key
4. Add it to your `.env` file: `KALSHI_API_KEY=your_key_here`

The API key will be automatically loaded from the `.env` file and used in all requests.

**Note**: Without a valid API key, the dashboard will show "No market data available" error.

## Testing

Run built-in tests for each module:

```bash
# Test data loader
python data_loader.py

# Test benchmarks
python benchmarks.py

# Test analyzer
python analyzer.py

# Test hedger
python hedger.py
```

## Troubleshooting

### Dashboard won't start
```bash
# Ensure streamlit is installed
pip install streamlit

# Check port availability
streamlit run dashboard.py --server.port 8501
```

### API connection errors
- Check internet connection
- Verify Kalshi API is accessible
- Check firewall settings
- Review error logs in dashboard
- Ensure you have a valid API key in your `.env` file

### No markets loading
- Click "Refresh Markets" button
- Check cache info in sidebar
- Try different category filters
- Review console for error messages
- Verify API key is correctly configured

## Contributing

Contributions are welcome! Areas for improvement:

- Integrate actual benchmark sources
- Add more sophisticated correlation analysis
- Implement advanced hedging strategies
- Add historical data analysis
- Create automated trading signals
- Improve UI/UX

## License

This project is provided as-is for educational and research purposes.

## Disclaimer

This tool is for informational purposes only. Not financial advice. Always do your own research before trading prediction markets. Past performance does not guarantee future results.

## Support

For issues or questions:
1. Check this README
2. Review module docstrings
3. Check error logs
4. Test individual modules

---

**Happy Trading! 📊🚀**
