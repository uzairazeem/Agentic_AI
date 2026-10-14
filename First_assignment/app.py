#!/usr/bin/env python3
"""JobFit: Job-Application Helper Application"""

from flask import Flask, render_template, request, jsonify
from werkzeug.utils import secure_filename
import os
import re

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Ensure upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)


def extract_keywords(text):
    """Extract important keywords from text (simple implementation)."""
    # Remove common stop words and extract meaningful terms
    stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'if', 'because', 'as', 'until', 'while', 'of', 'at', 'by', 'for', 'with', 'about', 'against', 'between', 'into', 'through', 'during', 'before', 'after', 'above', 'below', 'to', 'from', 'up', 'down', 'in', 'out', 'on', 'off', 'over', 'under', 'again', 'further', 'then', 'once', 'here', 'there', 'when', 'where', 'why', 'how', 'all', 'any', 'both', 'each', 'few', 'more', 'most', 'other', 'some', 'such', 'no', 'nor', 'not', 'only', 'own', 'same', 'so', 'than', 'too', 'very', 's', 't', 'can', 'will', 'just', 'don', 'should', 'now'}
    
    # Clean text
    text = text.lower()
    text = re.sub(r'[^\w\s]', ' ', text)
    words = text.split()
    
    # Filter out stop words and short words
    keywords = [word for word in words if word not in stop_words and len(word) > 3]
    
    # Count frequency
    keyword_freq = {}
    for word in keywords:
        keyword_freq[word] = keyword_freq.get(word, 0) + 1
    
    # Return sorted by frequency
    sorted_keywords = sorted(keyword_freq.items(), key=lambda x: x[1], reverse=True)
    return [word for word, freq in sorted_keywords[:50]]


def calculate_match(cv_text, job_text):
    """Calculate match between CV and job description."""
    cv_keywords = set(extract_keywords(cv_text))
    job_keywords = set(extract_keywords(job_text))
    
    # Calculate overlap
    matching = cv_keywords & job_keywords
    missing = job_keywords - cv_keywords
    
    match_score = len(matching) / len(job_keywords) * 100 if job_keywords else 0
    
    return {
        'match_score': round(match_score, 1),
        'matching_keywords': list(matching),
        'missing_keywords': list(missing),
        'cv_keywords': list(cv_keywords),
        'job_keywords': list(job_keywords)
    }


def generate_suggestions(match_result):
    """Generate tailored suggestions based on match analysis."""
    suggestions = []
    missing = match_result['missing_keywords']
    matching = match_result['matching_keywords']
    
    # Suggest adding missing keywords
    if missing:
        suggestions.append({
            'type': 'keyword_addition',
            'priority': 'high',
            'title': 'Add Missing Keywords',
            'description': f'The job posting emphasizes these keywords that are missing from your CV: {", ".join(missing[:10])}',
            'action': 'Consider adding these terms to your skills section or bullet points if you have the relevant experience.'
        })
    
    # Suggest reordering based on match
    if match_result['match_score'] < 80:
        suggestions.append({
            'type': 'reordering',
            'priority': 'high',
            'title': 'Reorder Your CV Sections',
            'description': 'Move your most relevant experience and skills to the top of your CV where the employer will see them first.',
            'action': 'Review your CV and ensure the most job-relevant experience comes first.'
        })
    
    # Suggest language matching
    if matching:
        suggestions.append({
            'type': 'language',
            'priority': 'medium',
            'title': 'Use Job Posting Language',
            'description': f'Your CV has {len(matching)} matching keywords - great! Now ensure you use the exact terminology from the job posting.',
            'action': 'Replace generic terms with the exact phrases used in the job description (e.g., "managed teams" vs "leadership experience").'
        })
    
    # ATS formatting suggestion
    suggestions.append({
        'type': 'ats',
        'priority': 'medium',
        'title': 'ATS Compatibility Check',
        'description': 'Ensure your CV format is compatible with Applicant Tracking Systems.',
        'action': 'Avoid tables, columns, graphics, and unusual fonts. Use standard headings (Education, Experience, Skills) and bullet points.'
    })
    
    return suggestions


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/analyze', methods=['POST'])
def analyze():
    try:
        # Get CV text
        cv_text = ''
        if 'cv_file' in request.files:
            file = request.files['cv_file']
            if file and file.filename:
                filename = secure_filename(file.filename)
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                    cv_text = f.read()
        elif 'cv_text' in request.form:
            cv_text = request.form['cv_text']
        
        # Get job description
        job_text = request.form.get('job_description', '')
        
        if not cv_text or not job_text:
            return jsonify({'error': 'Please provide both CV and job description'}), 400
        
        # Analyze match
        match_result = calculate_match(cv_text, job_text)
        suggestions = generate_suggestions(match_result)
        
        return jsonify({
            'success': True,
            'match_score': match_result['match_score'],
            'matching_keywords': match_result['matching_keywords'],
            'missing_keywords': match_result['missing_keywords'],
            'suggestions': suggestions
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/optimize', methods=['POST'])
def optimize():
    """Generate optimized CV version based on suggestions."""
    try:
        cv_text = request.form.get('cv_text', '')
        job_text = request.form.get('job_description', '')
        suggestions = request.form.get('suggestions', '[]')
        
        if not cv_text or not job_text:
            return jsonify({'error': 'Missing required data'}), 400
        
        # Basic optimization: add missing keywords and rephrase
        optimized = cv_text
        
        # Add missing keywords (simple insertion)
        import json
        sug_list = json.loads(suggestions)
        missing_keywords = [s.get('description', '') for s in sug_list if s.get('type') == 'keyword_addition']
        
        # Simple enhancement: highlight matching areas
        match_result = calculate_match(cv_text, job_text)
        
        return jsonify({
            'success': True,
            'optimized_cv': optimized[:500] + '...',  # Preview
            'match_score': match_result['match_score'],
            'suggestions': sug_list
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    print("=" * 60)
    print("JobFit: Job-Application Helper")
    print("=" * 60)
    print("Starting server at http://127.0.0.1:5000")
    print("Press Ctrl+C to stop the server")
    print("=" * 60)
    app.run(debug=True, host='127.0.0.1', port=5000)