# Box Scanner - Algorithmic Trading Tool

A comprehensive Python application for scanning stocks using Darvas Box and Potter Box pattern recognition methods.

## Features

### 📊 **Darvas Box Scanner**
- Identifies consecutive higher highs and higher lows
- Marks box top when price makes new high followed by pullback
- Signals buy when price breaks above box top
- Includes volume confirmation and trend analysis

### 📈 **Potter Box Scanner**
- Configurable lookback period (default: 20 days)
- Adjustable breakout threshold (default: 1%)
- Computes highest high and lowest low over specified period
- Signals buy when price exceeds highest_high * (1 + threshold)

### 🔍 **Advanced Features**
- **Signal Scoring**: Each signal includes a strength score (0-1) based on:
  - Volume confirmation
  - Box quality (range percentage)
  - Trend confirmation (SMA comparison)
  - Price momentum
- **Historical Data**: Fetches 6+ months of daily OHLCV data
- **Technical Indicators**: Includes 20-day and 50-day SMAs
- **Error Handling**: Robust error handling for data fetching and processing
- **Progress Logging**: Real-time progress updates during scanning

## Installation

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Required Packages**:
   - `pandas>=1.5.0`
   - `numpy>=1.21.0`
   - `yfinance>=0.2.0`

## Usage

### Basic Usage

```bash
python box_scanner.py
```

This will:
- Use the default watchlist (20 popular stocks)
- Scan using both Darvas and Potter Box methods
- Display results in console
- Save results to timestamped CSV file

### Custom Watchlist

Create a CSV file with your ticker symbols:

```csv
Ticker
AAPL
MSFT
GOOGL
TSLA
NVDA
```

Then modify the main function in `box_scanner.py`:

```python
# Uncomment and modify this line in main():
scanner.load_watchlist_from_csv("your_watchlist.csv")
```

### Custom Parameters

Modify the scan parameters in the `main()` function:

```python
results = scanner.scan_all_tickers(
    potter_lookback=30,    # 30-day lookback for Potter Box
    potter_threshold=0.02  # 2% breakout threshold
)
```

## Output

### Console Output
```
Box Scanner - Algorithmic Trading Tool
==================================================
Scanning 20 tickers...
Watchlist: AAPL, MSFT, GOOGL, AMZN, TSLA, NVDA, META, NFLX, AMD, INTC...

================================================================================
BOX SCANNER RESULTS
================================================================================
Total signals found: 8
Showing top 15 results:
================================================================================

AAPL - Darvas Box
  Breakout Date: 2024-01-15
  Box Top: $185.50
  Breakout Price: $187.25
  Signal Score: 0.85
  Volume Ratio: 1.75
  Box Range: 12.3%
----------------------------------------
```

### CSV Output
Results are automatically saved to `box_scanner_results_YYYYMMDD_HHMMSS.csv` with columns:
- `ticker`: Stock symbol
- `method`: Scan method used
- `box_top`: Top of the box
- `box_bottom`: Bottom of the box
- `breakout_price`: Price at breakout
- `breakout_date`: Date of breakout
- `signal_score`: Signal strength (0-1)
- `volume_ratio`: Volume vs 20-day average
- `box_range_pct`: Box range as percentage

## Algorithm Details

### Darvas Box Algorithm
1. **Box Formation**: Look for 20-day periods with clear highs and lows
2. **Pullback Confirmation**: Require at least 2 days of pullback below box top
3. **Breakout Detection**: Signal when price closes 1% above box top
4. **Quality Filters**: Minimum 5% box range, volume confirmation

### Potter Box Algorithm
1. **Period Analysis**: Calculate highest high and lowest low over N days
2. **Breakout Threshold**: Signal when price exceeds `highest_high * (1 + threshold)`
3. **Configurable Parameters**: Adjustable lookback period and breakout percentage
4. **Signal Scoring**: Based on volume, trend, and momentum factors

## Signal Scoring System

Both methods use a 0-1 scoring system based on:

- **Volume Confirmation** (30%): Current volume vs 20-day average
- **Box Quality** (20%): Box range percentage
- **Trend Confirmation** (20%): 20-day SMA vs 50-day SMA
- **Price Momentum** (30%): Recent price change

## Error Handling

The application includes comprehensive error handling:
- Network connectivity issues
- Invalid ticker symbols
- Insufficient historical data
- Data quality problems
- Graceful interruption handling

## Performance

- **Data Fetching**: Uses yfinance for reliable market data
- **Processing**: Efficient pandas operations for large datasets
- **Memory**: Optimized for processing multiple tickers
- **Progress**: Real-time logging of scan progress

## Customization

### Adding New Scan Methods
Extend the `BoxScanner` class with new methods:

```python
def scan_custom_method(self, df: pd.DataFrame) -> List[Dict]:
    # Your custom scanning logic
    pass
```

### Modifying Signal Scoring
Adjust the scoring functions:
- `_calculate_darvas_score()`
- `_calculate_potter_score()`

### Custom Technical Indicators
Add new indicators in `fetch_historical_data()`:

```python
df['RSI'] = calculate_rsi(df['Close'])
df['MACD'] = calculate_macd(df['Close'])
```

## Troubleshooting

### Common Issues

1. **No Data Found**: Check ticker symbol validity
2. **Network Errors**: Verify internet connection
3. **Memory Issues**: Reduce watchlist size for large datasets
4. **Rate Limiting**: yfinance may throttle requests for many tickers

### Debug Mode
Enable detailed logging:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## License

This project is for educational and research purposes. Please ensure compliance with your broker's terms of service when using for actual trading.

## Disclaimer

This tool is for educational purposes only. Past performance does not guarantee future results. Always conduct your own research and consider consulting with a financial advisor before making investment decisions. 