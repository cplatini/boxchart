#!/usr/bin/env python3
"""
Box Scanner - Algorithmic Trading Tool
Implements Darvas Box and Potter Box scanning methods for stock analysis.
"""

import pandas as pd
import numpy as np
import yfinance as yf
from datetime import datetime, timedelta
import warnings
import sys
from typing import List, Dict, Tuple, Optional
import logging

# Suppress warnings for cleaner output
warnings.filterwarnings('ignore')

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class BoxScanner:
    """Main class for box scanning operations."""
    
    def __init__(self, watchlist: List[str] = None):
        """
        Initialize the box scanner.
        
        Args:
            watchlist: List of ticker symbols to scan
        """
        self.watchlist = watchlist or self._get_default_watchlist()
        self.results = []
        
    def _get_default_watchlist(self) -> List[str]:
        """Get default watchlist of popular stocks."""
        return [
            'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA', 'NVDA', 'META', 'NFLX',
            'AMD', 'INTC', 'CRM', 'ORCL', 'ADBE', 'PYPL', 'SQ', 'ZM',
            'SPY', 'QQQ', 'IWM', 'DIA'
        ]
    
    def load_watchlist_from_csv(self, filepath: str) -> None:
        """
        Load watchlist from CSV file.
        
        Args:
            filepath: Path to CSV file with ticker symbols
        """
        try:
            df = pd.read_csv(filepath)
            # Assume first column contains ticker symbols
            self.watchlist = df.iloc[:, 0].tolist()
            logger.info(f"Loaded {len(self.watchlist)} tickers from {filepath}")
        except Exception as e:
            logger.error(f"Error loading watchlist from {filepath}: {e}")
            logger.info("Using default watchlist")
    
    def fetch_historical_data(self, ticker: str, period: str = "6mo") -> Optional[pd.DataFrame]:
        """
        Fetch historical daily price data for a ticker.
        
        Args:
            ticker: Stock ticker symbol
            period: Time period to fetch (default: 6 months)
            
        Returns:
            DataFrame with OHLCV data or None if error
        """
        try:
            logger.info(f"Fetching data for {ticker}...")
            stock = yf.Ticker(ticker)
            df = stock.history(period=period)
            
            if df.empty:
                logger.warning(f"No data found for {ticker}")
                return None
                
            # Add technical indicators
            df['SMA_20'] = df['Close'].rolling(window=20).mean()
            df['SMA_50'] = df['Close'].rolling(window=50).mean()
            
            logger.info(f"Successfully fetched {len(df)} days of data for {ticker}")
            return df
            
        except Exception as e:
            logger.error(f"Error fetching data for {ticker}: {e}")
            return None
    
    def scan_darvas(self, df: pd.DataFrame) -> List[Dict]:
        """
        Scan for Darvas Box patterns.
        
        Darvas Box Rules:
        1. Identify consecutive higher highs and higher lows
        2. Mark box top when price makes new high followed by pullback
        3. Signal buy when price breaks above box top
        
        Args:
            df: DataFrame with OHLCV data
            
        Returns:
            List of Darvas Box signals
        """
        signals = []
        
        if len(df) < 50:  # Need sufficient data
            return signals
            
        # Calculate rolling highs and lows
        df = df.copy()
        df['High_20'] = df['High'].rolling(window=20).max()
        df['Low_20'] = df['Low'].rolling(window=20).min()
        
        # Find potential Darvas boxes
        for i in range(50, len(df) - 1):
            current_price = df['Close'].iloc[i]
            current_high = df['High'].iloc[i]
            current_low = df['Low'].iloc[i]
            
            # Look back 20 days for box formation
            lookback_start = max(0, i - 20)
            recent_highs = df['High'].iloc[lookback_start:i]
            recent_lows = df['Low'].iloc[lookback_start:i]
            
            if len(recent_highs) < 10:
                continue
                
            # Find box top (highest high in lookback period)
            box_top = recent_highs.max()
            box_bottom = recent_lows.min()
            
            # Check if we have a valid box (minimum 5% range)
            box_range = (box_top - box_bottom) / box_bottom
            if box_range < 0.05:
                continue
                
            # Check for breakout above box top
            breakout_threshold = box_top * 1.01  # 1% above box top
            if current_price > breakout_threshold:
                # Verify box formation with pullback
                pullback_days = 0
                for j in range(i-1, max(i-10, lookback_start), -1):
                    if df['Close'].iloc[j] < box_top * 0.98:  # 2% below box top
                        pullback_days += 1
                    else:
                        break
                
                if pullback_days >= 2:  # At least 2 days of pullback
                    signal_score = self._calculate_darvas_score(df, i, box_top, box_bottom)
                    
                    signals.append({
                        'method': 'Darvas Box',
                        'box_top': box_top,
                        'box_bottom': box_bottom,
                        'breakout_price': current_price,
                        'breakout_date': df.index[i],
                        'signal_score': signal_score,
                        'volume_ratio': df['Volume'].iloc[i] / df['Volume'].rolling(20).mean().iloc[i],
                        'box_range_pct': box_range * 100
                    })
        
        return signals
    
    def scan_potter(self, df: pd.DataFrame, lookback_days: int = 20, 
                    breakout_threshold: float = 0.01) -> List[Dict]:
        """
        Scan for Potter Box patterns.
        
        Potter Box Rules:
        1. Compute highest high and lowest low over N days
        2. Signal buy when price exceeds highest_high * (1 + threshold)
        
        Args:
            df: DataFrame with OHLCV data
            lookback_days: Number of days to look back (default: 20)
            breakout_threshold: Breakout threshold as decimal (default: 0.01 = 1%)
            
        Returns:
            List of Potter Box signals
        """
        signals = []
        
        if len(df) < lookback_days + 10:
            return signals
            
        df = df.copy()
        
        for i in range(lookback_days, len(df) - 1):
            current_price = df['Close'].iloc[i]
            
            # Calculate highest high and lowest low over lookback period
            lookback_start = i - lookback_days
            period_high = df['High'].iloc[lookback_start:i].max()
            period_low = df['Low'].iloc[lookback_start:i].min()
            
            # Check for breakout
            breakout_price = period_high * (1 + breakout_threshold)
            
            if current_price > breakout_price:
                # Calculate signal strength
                signal_score = self._calculate_potter_score(df, i, period_high, period_low, lookback_days)
                
                signals.append({
                    'method': f'Potter Box ({lookback_days}d)',
                    'box_top': period_high,
                    'box_bottom': period_low,
                    'breakout_price': current_price,
                    'breakout_date': df.index[i],
                    'signal_score': signal_score,
                    'volume_ratio': df['Volume'].iloc[i] / df['Volume'].rolling(20).mean().iloc[i],
                    'box_range_pct': ((period_high - period_low) / period_low) * 100,
                    'breakout_threshold': breakout_threshold * 100
                })
        
        return signals
    
    def _calculate_darvas_score(self, df: pd.DataFrame, index: int, box_top: float, 
                               box_bottom: float) -> float:
        """Calculate signal strength for Darvas Box."""
        score = 0.0
        
        # Volume confirmation
        current_volume = df['Volume'].iloc[index]
        avg_volume = df['Volume'].rolling(20).mean().iloc[index]
        if current_volume > avg_volume * 1.5:
            score += 0.3
        
        # Box quality (larger range = better)
        box_range = (box_top - box_bottom) / box_bottom
        if box_range > 0.1:
            score += 0.2
        elif box_range > 0.05:
            score += 0.1
        
        # Trend confirmation
        sma_20 = df['SMA_20'].iloc[index]
        sma_50 = df['SMA_50'].iloc[index]
        if sma_20 > sma_50:
            score += 0.2
        
        # Price momentum
        price_change = (df['Close'].iloc[index] - df['Close'].iloc[index-5]) / df['Close'].iloc[index-5]
        if price_change > 0.02:
            score += 0.3
        
        return min(score, 1.0)
    
    def _calculate_potter_score(self, df: pd.DataFrame, index: int, period_high: float, 
                               period_low: float, lookback_days: int) -> float:
        """Calculate signal strength for Potter Box."""
        score = 0.0
        
        # Volume confirmation
        current_volume = df['Volume'].iloc[index]
        avg_volume = df['Volume'].rolling(20).mean().iloc[index]
        if current_volume > avg_volume * 1.3:
            score += 0.3
        
        # Box quality
        box_range = (period_high - period_low) / period_low
        if box_range > 0.08:
            score += 0.2
        elif box_range > 0.04:
            score += 0.1
        
        # Trend confirmation
        sma_20 = df['SMA_20'].iloc[index]
        sma_50 = df['SMA_50'].iloc[index]
        if sma_20 > sma_50:
            score += 0.2
        
        # Momentum
        price_change = (df['Close'].iloc[index] - df['Close'].iloc[index-5]) / df['Close'].iloc[index-5]
        if price_change > 0.015:
            score += 0.3
        
        return min(score, 1.0)
    
    def scan_all_tickers(self, potter_lookback: int = 20, 
                         potter_threshold: float = 0.01) -> pd.DataFrame:
        """
        Scan all tickers in watchlist using both methods.
        
        Args:
            potter_lookback: Lookback period for Potter Box
            potter_threshold: Breakout threshold for Potter Box
            
        Returns:
            DataFrame with all scan results
        """
        all_signals = []
        
        for ticker in self.watchlist:
            logger.info(f"Scanning {ticker}...")
            
            # Fetch data
            df = self.fetch_historical_data(ticker)
            if df is None:
                continue
            
            # Scan with both methods
            darvas_signals = self.scan_darvas(df)
            potter_signals = self.scan_potter(df, potter_lookback, potter_threshold)
            
            # Add ticker info to signals
            for signal in darvas_signals + potter_signals:
                signal['ticker'] = ticker
                all_signals.append(signal)
        
        # Convert to DataFrame
        if all_signals:
            results_df = pd.DataFrame(all_signals)
            results_df = results_df.sort_values('signal_score', ascending=False)
            return results_df
        else:
            return pd.DataFrame()
    
    def save_results(self, df: pd.DataFrame, filename: str = None) -> None:
        """
        Save results to CSV file.
        
        Args:
            df: Results DataFrame
            filename: Output filename (default: timestamped)
        """
        if df.empty:
            logger.warning("No results to save")
            return
            
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"box_scanner_results_{timestamp}.csv"
        
        try:
            df.to_csv(filename, index=False)
            logger.info(f"Results saved to {filename}")
        except Exception as e:
            logger.error(f"Error saving results: {e}")
    
    def print_results(self, df: pd.DataFrame, max_results: int = 20) -> None:
        """
        Print formatted results to console.
        
        Args:
            df: Results DataFrame
            max_results: Maximum number of results to display
        """
        if df.empty:
            print("\nNo signals found.")
            return
        
        print(f"\n{'='*80}")
        print("BOX SCANNER RESULTS")
        print(f"{'='*80}")
        print(f"Total signals found: {len(df)}")
        print(f"Showing top {min(max_results, len(df))} results:")
        print(f"{'='*80}")
        
        # Display top results
        top_results = df.head(max_results)
        
        for idx, row in top_results.iterrows():
            print(f"\n{row['ticker']} - {row['method']}")
            print(f"  Breakout Date: {row['breakout_date'].strftime('%Y-%m-%d')}")
            print(f"  Box Top: ${row['box_top']:.2f}")
            print(f"  Breakout Price: ${row['breakout_price']:.2f}")
            print(f"  Signal Score: {row['signal_score']:.2f}")
            print(f"  Volume Ratio: {row['volume_ratio']:.2f}")
            print(f"  Box Range: {row['box_range_pct']:.1f}%")
            print("-" * 40)


def main():
    """Main function to run the box scanner."""
    print("Box Scanner - Algorithmic Trading Tool")
    print("=" * 50)
    
    # Initialize scanner
    scanner = BoxScanner()
    
    # Optional: Load custom watchlist
    # scanner.load_watchlist_from_csv("watchlist.csv")
    
    print(f"Scanning {len(scanner.watchlist)} tickers...")
    print(f"Watchlist: {', '.join(scanner.watchlist[:10])}{'...' if len(scanner.watchlist) > 10 else ''}")
    
    # Run scans
    results = scanner.scan_all_tickers(
        potter_lookback=20,
        potter_threshold=0.01
    )
    
    # Display results
    scanner.print_results(results, max_results=15)
    
    # Save results
    scanner.save_results(results)
    
    print(f"\nScan completed. Found {len(results)} signals.")
    
    # Summary by method
    if not results.empty:
        print("\nSummary by method:")
        method_summary = results.groupby('method').size()
        for method, count in method_summary.items():
            print(f"  {method}: {count} signals")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nScan interrupted by user.")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        print(f"Error: {e}")
        sys.exit(1) 