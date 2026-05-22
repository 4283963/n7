import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import json
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def generate_mock_data(num_records=10000):
    np.random.seed(42)
    
    areas = ['朝阳区', '海淀区', '西城区', '东城区', '丰台区', 
             '通州区', '大兴区', '昌平区', '顺义区', '石景山区']
    
    bike_ids = [f'B{str(i).zfill(5)}' for i in range(1, 501)]
    
    start_times = []
    end_times = []
    start_areas = []
    end_areas = []
    bike_ids_list = []
    
    base_date = datetime(2024, 5, 15)
    
    for _ in range(num_records):
        hour = int(np.random.choice(
            np.arange(6, 22),
            p=[0.02, 0.05, 0.12, 0.15, 0.10, 0.06, 0.04, 0.03, 0.02, 
               0.02, 0.02, 0.03, 0.05, 0.08, 0.10, 0.11]
        ))
        minute = int(np.random.randint(0, 60))
        duration = int(np.random.randint(5, 45))
        
        start_time = base_date + timedelta(hours=hour, minutes=minute)
        end_time = start_time + timedelta(minutes=duration)
        
        start_area = np.random.choice(areas)
        end_area = np.random.choice(areas)
        
        start_times.append(start_time)
        end_times.append(end_time)
        start_areas.append(start_area)
        end_areas.append(end_area)
        bike_ids_list.append(np.random.choice(bike_ids))
    
    df = pd.DataFrame({
        'bike_id': bike_ids_list,
        'start_time': start_times,
        'end_time': end_times,
        'start_area': start_areas,
        'end_area': end_areas,
        'start_lat': np.random.uniform(39.8, 40.1, num_records),
        'start_lng': np.random.uniform(116.2, 116.6, num_records),
        'end_lat': np.random.uniform(39.8, 40.1, num_records),
        'end_lng': np.random.uniform(116.2, 116.6, num_records)
    })
    
    return df

def clean_data(df):
    try:
        if df is None or df.empty:
            logger.warning("Input DataFrame is empty")
            return pd.DataFrame()
        
        df = df.drop_duplicates()
        df = df.dropna(subset=['start_time', 'end_time', 'start_area', 'end_area'])
        
        df['start_time'] = pd.to_datetime(df['start_time'], errors='coerce')
        df['end_time'] = pd.to_datetime(df['end_time'], errors='coerce')
        
        df = df.dropna(subset=['start_time', 'end_time'])
        
        df = df[df['end_time'] > df['start_time']]
        
        df['duration'] = (df['end_time'] - df['start_time']).dt.total_seconds() / 60
        
        df = df[df['duration'] <= 120]
        
        df['start_hour'] = df['start_time'].dt.hour
        df['end_hour'] = df['end_time'].dt.hour
        
        logger.info(f"Data cleaning complete. {len(df)} valid records.")
        return df
        
    except Exception as e:
        logger.error(f"Error during data cleaning: {str(e)}")
        return pd.DataFrame()

def classify_time_period(hour):
    try:
        hour = int(hour)
        if 7 <= hour < 10:
            return 'morning_peak'
        elif 17 <= hour < 20:
            return 'evening_peak'
        else:
            return 'normal'
    except (ValueError, TypeError):
        return 'normal'

def calculate_tidal_flow(df):
    try:
        if df.empty:
            logger.warning("Empty DataFrame for tidal flow calculation")
            return {
                'morning_peak': {},
                'evening_peak': {},
                'total': {}
            }
        
        df['start_period'] = df['start_hour'].apply(classify_time_period)
        df['end_period'] = df['end_hour'].apply(classify_time_period)
        
        areas = sorted(df['start_area'].unique())
        
        tidal_data = {
            'morning_peak': {},
            'evening_peak': {},
            'total': {}
        }
        
        for area in areas:
            morning_in = int(len(df[(df['end_area'] == area) & (df['end_period'] == 'morning_peak')]))
            morning_out = int(len(df[(df['start_area'] == area) & (df['start_period'] == 'morning_peak')]))
            
            evening_in = int(len(df[(df['end_area'] == area) & (df['end_period'] == 'evening_peak')]))
            evening_out = int(len(df[(df['start_area'] == area) & (df['start_period'] == 'evening_peak')]))
            
            total_in = int(len(df[df['end_area'] == area]))
            total_out = int(len(df[df['start_area'] == area]))
            
            tidal_data['morning_peak'][area] = {
                'inflow': morning_in,
                'outflow': morning_out,
                'net_flow': int(morning_in - morning_out)
            }
            
            tidal_data['evening_peak'][area] = {
                'inflow': evening_in,
                'outflow': evening_out,
                'net_flow': int(evening_in - evening_out)
            }
            
            tidal_data['total'][area] = {
                'inflow': total_in,
                'outflow': total_out,
                'net_flow': int(total_in - total_out)
            }
        
        logger.info(f"Tidal flow calculation complete for {len(areas)} areas.")
        return tidal_data
        
    except Exception as e:
        logger.error(f"Error during tidal flow calculation: {str(e)}")
        return {
            'morning_peak': {},
            'evening_peak': {},
            'total': {}
        }

def get_tidal_statistics():
    try:
        df = generate_mock_data()
        df_clean = clean_data(df)
        tidal_data = calculate_tidal_flow(df_clean)
        
        areas = list(tidal_data['morning_peak'].keys())
        
        if not areas:
            logger.warning("No areas found in tidal data")
            return {
                'areas': [],
                'morning_peak': {'inflow': [], 'outflow': [], 'net_flow': []},
                'evening_peak': {'inflow': [], 'outflow': [], 'net_flow': []},
                'summary': {
                    'morning_positive_net': [],
                    'morning_negative_net': [],
                    'evening_positive_net': [],
                    'evening_negative_net': []
                }
            }
        
        morning_net = [tidal_data['morning_peak'][area]['net_flow'] for area in areas]
        evening_net = [tidal_data['evening_peak'][area]['net_flow'] for area in areas]
        
        result = {
            'areas': areas,
            'morning_peak': {
                'inflow': [tidal_data['morning_peak'][area]['inflow'] for area in areas],
                'outflow': [tidal_data['morning_peak'][area]['outflow'] for area in areas],
                'net_flow': morning_net
            },
            'evening_peak': {
                'inflow': [tidal_data['evening_peak'][area]['inflow'] for area in areas],
                'outflow': [tidal_data['evening_peak'][area]['outflow'] for area in areas],
                'net_flow': evening_net
            },
            'summary': {
                'morning_positive_net': [area for area, net in zip(areas, morning_net) if net > 0],
                'morning_negative_net': [area for area, net in zip(areas, morning_net) if net < 0],
                'evening_positive_net': [area for area, net in zip(areas, evening_net) if net > 0],
                'evening_negative_net': [area for area, net in zip(areas, evening_net) if net < 0]
            }
        }
        
        logger.info("Tidal statistics generated successfully")
        return result
        
    except Exception as e:
        logger.error(f"Error generating tidal statistics: {str(e)}")
        return {
            'areas': [],
            'morning_peak': {'inflow': [], 'outflow': [], 'net_flow': []},
            'evening_peak': {'inflow': [], 'outflow': [], 'net_flow': []},
            'summary': {
                'morning_positive_net': [],
                'morning_negative_net': [],
                'evening_positive_net': [],
                'evening_negative_net': []
            }
        }

def get_time_series_data():
    try:
        df = generate_mock_data()
        df_clean = clean_data(df)
        
        if df_clean.empty:
            logger.warning("Empty DataFrame for time series")
            return {
                'hours': list(range(6, 22)),
                'inflow': [0] * 16,
                'outflow': [0] * 16
            }
        
        hourly_data = {}
        for hour in range(6, 22):
            hourly_data[hour] = {
                'inflow': int(len(df_clean[df_clean['end_hour'] == hour])),
                'outflow': int(len(df_clean[df_clean['start_hour'] == hour]))
            }
        
        result = {
            'hours': [int(h) for h in hourly_data.keys()],
            'inflow': [int(v['inflow']) for v in hourly_data.values()],
            'outflow': [int(v['outflow']) for v in hourly_data.values()]
        }
        
        logger.info("Time series data generated successfully")
        return result
        
    except Exception as e:
        logger.error(f"Error generating time series data: {str(e)}")
        return {
            'hours': list(range(6, 22)),
            'inflow': [0] * 16,
            'outflow': [0] * 16
        }

def calculate_hourly_net_flow(df):
    try:
        if df.empty:
            return {}
        
        areas = sorted(df['start_area'].unique())
        hours = range(6, 22)
        
        hourly_net_flow = {}
        
        for area in areas:
            hourly_net_flow[area] = {}
            for hour in hours:
                inflow = int(len(df[(df['end_area'] == area) & (df['end_hour'] == hour)]))
                outflow = int(len(df[(df['start_area'] == area) & (df['start_hour'] == hour)]))
                hourly_net_flow[area][hour] = inflow - outflow
        
        return hourly_net_flow
        
    except Exception as e:
        logger.error(f"Error calculating hourly net flow: {str(e)}")
        return {}

def calculate_pileup_warnings(threshold=80, consecutive_hours=3):
    try:
        df = generate_mock_data()
        df_clean = clean_data(df)
        
        if df_clean.empty:
            return []
        
        hourly_net_flow = calculate_hourly_net_flow(df_clean)
        
        if not hourly_net_flow:
            return []
        
        warnings = []
        areas = sorted(df_clean['start_area'].unique())
        hours = range(6, 22)
        
        for area in areas:
            area_hourly = hourly_net_flow.get(area, {})
            
            for i in range(len(hours) - consecutive_hours + 1):
                start_hour = list(hours)[i]
                end_hour = list(hours)[i + consecutive_hours - 1]
                
                net_flows = []
                for h in range(start_hour, end_hour + 1):
                    net_flows.append(area_hourly.get(h, 0))
                
                if all(net >= threshold for net in net_flows):
                    total_excess = sum(net_flows)
                    dispatch_count = int(total_excess * 0.6)
                    
                    warning = {
                        'area': area,
                        'start_hour': int(start_hour),
                        'end_hour': int(end_hour),
                        'time_range': f"{start_hour}:00 - {end_hour}:00",
                        'consecutive_hours': consecutive_hours,
                        'threshold': threshold,
                        'hourly_net_flow': net_flows,
                        'total_excess': int(total_excess),
                        'recommended_dispatch': dispatch_count,
                        'severity': 'high' if total_excess > 500 else ('medium' if total_excess > 300 else 'low')
                    }
                    warnings.append(warning)
        
        warnings.sort(key=lambda x: x['total_excess'], reverse=True)
        
        logger.info(f"Pileup warnings generated: {len(warnings)} high-risk areas found")
        return warnings
        
    except Exception as e:
        logger.error(f"Error calculating pileup warnings: {str(e)}")
        return []

def get_pileup_warning_data():
    try:
        warnings = calculate_pileup_warnings()
        
        if not warnings:
            return {
                'warnings': [],
                'summary': {
                    'total_warnings': 0,
                    'high_severity': 0,
                    'medium_severity': 0,
                    'low_severity': 0,
                    'total_dispatch_needed': 0
                }
            }
        
        high_count = sum(1 for w in warnings if w['severity'] == 'high')
        medium_count = sum(1 for w in warnings if w['severity'] == 'medium')
        low_count = sum(1 for w in warnings if w['severity'] == 'low')
        total_dispatch = sum(w['recommended_dispatch'] for w in warnings)
        
        result = {
            'warnings': warnings,
            'summary': {
                'total_warnings': len(warnings),
                'high_severity': high_count,
                'medium_severity': medium_count,
                'low_severity': low_count,
                'total_dispatch_needed': total_dispatch
            }
        }
        
        return result
        
    except Exception as e:
        logger.error(f"Error getting pileup warning data: {str(e)}")
        return {
            'warnings': [],
            'summary': {
                'total_warnings': 0,
                'high_severity': 0,
                'medium_severity': 0,
                'low_severity': 0,
                'total_dispatch_needed': 0
            }
        }

if __name__ == '__main__':
    result = get_tidal_statistics()
    print(json.dumps(result, ensure_ascii=False, indent=2))
