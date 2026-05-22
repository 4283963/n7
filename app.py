from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
import data_process
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/api/tidal-statistics')
def tidal_statistics():
    try:
        result = data_process.get_tidal_statistics()
        return jsonify(result)
    except Exception as e:
        logger.error(f"Error in tidal_statistics endpoint: {str(e)}")
        return jsonify({
            'error': 'Failed to generate tidal statistics',
            'areas': [],
            'morning_peak': {'inflow': [], 'outflow': [], 'net_flow': []},
            'evening_peak': {'inflow': [], 'outflow': [], 'net_flow': []},
            'summary': {
                'morning_positive_net': [],
                'morning_negative_net': [],
                'evening_positive_net': [],
                'evening_negative_net': []
            }
        }), 500

@app.route('/api/time-series')
def time_series():
    try:
        result = data_process.get_time_series_data()
        return jsonify(result)
    except Exception as e:
        logger.error(f"Error in time_series endpoint: {str(e)}")
        return jsonify({
            'error': 'Failed to generate time series data',
            'hours': list(range(6, 22)),
            'inflow': [0] * 16,
            'outflow': [0] * 16
        }), 500

@app.route('/api/area-detail/<area_name>')
def area_detail(area_name):
    try:
        stats = data_process.get_tidal_statistics()
        
        if not stats.get('areas'):
            return jsonify({'error': 'No data available'}), 503
        
        area_index = stats['areas'].index(area_name) if area_name in stats['areas'] else -1
        
        if area_index == -1:
            return jsonify({'error': 'Area not found', 'available_areas': stats['areas']}), 404
        
        result = {
            'area': area_name,
            'morning_peak': {
                'inflow': stats['morning_peak']['inflow'][area_index],
                'outflow': stats['morning_peak']['outflow'][area_index],
                'net_flow': stats['morning_peak']['net_flow'][area_index]
            },
            'evening_peak': {
                'inflow': stats['evening_peak']['inflow'][area_index],
                'outflow': stats['evening_peak']['outflow'][area_index],
                'net_flow': stats['evening_peak']['net_flow'][area_index]
            }
        }
        return jsonify(result)
    except Exception as e:
        logger.error(f"Error in area_detail endpoint: {str(e)}")
        return jsonify({'error': 'Failed to get area details'}), 500

@app.route('/api/pileup-warnings')
def pileup_warnings():
    try:
        result = data_process.get_pileup_warning_data()
        return jsonify(result)
    except Exception as e:
        logger.error(f"Error in pileup_warnings endpoint: {str(e)}")
        return jsonify({
            'error': 'Failed to generate pileup warnings',
            'warnings': [],
            'summary': {
                'total_warnings': 0,
                'high_severity': 0,
                'medium_severity': 0,
                'low_severity': 0,
                'total_dispatch_needed': 0
            }
        }), 500

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5001)
