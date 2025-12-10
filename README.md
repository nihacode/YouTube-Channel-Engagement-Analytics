# YouTube Channel Engagement Analytics

Primary stack:
- YouTube Data API v3
- Python (pandas, numpy)
- Excel/CSV
- Tableau

Quick start:
1. Create a virtual environment and install dependencies:
   pip install -r requirements.txt

2. Set your API key in the environment:
   - Linux/macOS: export YOUTUBE_API_KEY="your_key"
   - Windows PowerShell: $env:YOUTUBE_API_KEY="your_key"

3. Run collection (test small first):
   YOUTUBE_API_KEY=your_key python src/yt_collect.py --max-channels 5 --max-videos 10

4. Clean data:
   python src/clean_data.py

5. Generate Tableau dataset:
   python src/analysis.py

Outputs:
- data/youtube_channels.csv
- data/youtube_videos.csv
- data/youtube_channels_clean.csv
- data/youtube_videos_clean.csv
- data/engagement_for_tableau.csv

Notes:
- Do not commit your API key.
- Adjust --max-channels and --max-videos to manage quota.
