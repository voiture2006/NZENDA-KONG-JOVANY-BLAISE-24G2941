from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import json
import os
from datetime import datetime
import csv
import io

app = Flask(__name__, static_folder='.', static_url_path='')
CORS(app)

# Fichier unique de données
DATA_FILE = 'donner.json'

# ============= FONCTIONS UTILITAIRES =============
def load_data():
    """Charge toutes les données depuis le fichier unique"""
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {
        'livres': [],
        'avis': [],
        'preferences': [],
        'utilisateurs': []
    }

def save_data(data):
    """Sauvegarde toutes les données dans le fichier unique"""
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

# ============= ROUTES API =============
@app.route('/')
def serve_index():
    return send_file('index.html')

@app.route('/<path:path>')
def serve_static(path):
    return send_file(path)

# LIVRES
@app.route('/api/livres', methods=['GET'])
def get_livres():
    data = load_data()
    return jsonify(data['livres'])

@app.route('/api/livres', methods=['POST'])
def add_livre():
    try:
        data = load_data()
        new_livre = {
            'id': int(datetime.now().timestamp() * 1000),
            'titre': request.json.get('titre'),
            'auteur': request.json.get('auteur'),
            'genre': request.json.get('genre'),
            'annee_publication': int(request.json.get('annee_publication', 2024)),
            'nb_pages': int(request.json.get('nb_pages', 0)),
            'editeur': request.json.get('editeur', ''),
            'isbn': request.json.get('isbn', ''),
            'exemplaires': int(request.json.get('exemplaires', 1)),
            'exemplaires_disponibles': int(request.json.get('exemplaires', 1)),
            'resume': request.json.get('resume', ''),
            'statut': 'disponible',
            'nb_avis': 0,
            'note_moyenne': 0,
            'date_creation': datetime.now().isoformat()
        }
        data['livres'].append(new_livre)
        save_data(data)
        return jsonify(new_livre), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/livres/<int:livre_id>', methods=['DELETE'])
def delete_livre(livre_id):
    data = load_data()
    data['livres'] = [l for l in data['livres'] if l.get('id') != livre_id]
    save_data(data)
    return jsonify({'message': 'Livre supprimé'})

# RECHERCHE
@app.route('/api/recherche', methods=['GET'])
def search_books():
    query = request.args.get('q', '').lower()
    genre = request.args.get('genre', 'all')
    data = load_data()
    livres = data['livres']
    
    if genre != 'all':
        livres = [l for l in livres if l.get('genre', '').lower() == genre.lower()]
    if query:
        livres = [l for l in livres if query in l.get('titre', '').lower() or query in l.get('auteur', '').lower()]
    
    return jsonify(livres)

# AVIS
@app.route('/api/avis', methods=['GET'])
def get_avis():
    data = load_data()
    return jsonify(data['avis'])

@app.route('/api/avis', methods=['POST'])
def add_avis():
    try:
        data = load_data()
        new_avis = {
            'id': int(datetime.now().timestamp() * 1000),
            'livre_id': int(request.json.get('livre_id')),
            'livre_titre': request.json.get('livre_titre'),
            'utilisateur': request.json.get('utilisateur', 'Anonyme'),
            'note': float(request.json.get('note')),
            'commentaire': request.json.get('commentaire', ''),
            'date': datetime.now().isoformat()
        }
        data['avis'].append(new_avis)
        
        # Mise à jour des stats du livre
        livre_avis = [a for a in data['avis'] if a.get('livre_id') == new_avis['livre_id']]
        nb_avis = len(livre_avis)
        note_moyenne = sum(a.get('note', 0) for a in livre_avis) / nb_avis if nb_avis > 0 else 0
        
        for livre in data['livres']:
            if livre.get('id') == new_avis['livre_id']:
                livre['nb_avis'] = nb_avis
                livre['note_moyenne'] = round(note_moyenne, 2)
                break
        
        save_data(data)
        return jsonify(new_avis), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/avis/livre/<int:livre_id>', methods=['GET'])
def get_avis_by_livre(livre_id):
    data = load_data()
    avis_livre = [a for a in data['avis'] if a.get('livre_id') == livre_id]
    return jsonify(avis_livre)

# PRÉFÉRENCES
@app.route('/api/preferences', methods=['GET'])
def get_preferences():
    data = load_data()
    return jsonify(data['preferences'])

@app.route('/api/preferences', methods=['POST'])
def add_preference():
    try:
        data = load_data()
        existing = next((p for p in data['preferences'] if p.get('utilisateur') == request.json.get('utilisateur')), None)
        
        if existing:
            existing.update(request.json)
        else:
            new_pref = {
                'id': int(datetime.now().timestamp() * 1000),
                'utilisateur': request.json.get('utilisateur'),
                'genre_prefere': request.json.get('genre_prefere', ''),
                'auteur_prefere': request.json.get('auteur_prefere', ''),
                'livres_aimes': request.json.get('livres_aimes', []),
                'date': datetime.now().isoformat()
            }
            data['preferences'].append(new_pref)
        
        save_data(data)
        return jsonify({'message': 'Préférences enregistrées'}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/preferences/<utilisateur>', methods=['GET'])
def get_preference_by_user(utilisateur):
    data = load_data()
    pref = next((p for p in data['preferences'] if p.get('utilisateur') == utilisateur), None)
    if pref:
        return jsonify(pref)
    return jsonify({'error': 'Utilisateur non trouvé'}), 404

# UTILISATEURS
@app.route('/api/utilisateurs', methods=['GET'])
def get_utilisateurs():
    data = load_data()
    return jsonify(data.get('utilisateurs', []))

# RECOMMANDATIONS
@app.route('/api/recommandations/<utilisateur>', methods=['GET'])
def get_recommendations(utilisateur):
    data = load_data()
    pref = next((p for p in data['preferences'] if p.get('utilisateur') == utilisateur), None)
    livres = data['livres']
    
    if not pref:
        livres_tries = sorted(livres, key=lambda l: l.get('note_moyenne', 0), reverse=True)
        recommandations = [{'livre': l, 'raison': 'Le mieux noté'} for l in livres_tries[:5]]
        return jsonify({'recommendations': recommandations})
    
    genre_pref = pref.get('genre_prefere', '').lower()
    recommandations = []
    for livre in livres:
        raison = None
        score = 0
        if genre_pref and livre.get('genre', '').lower() == genre_pref:
            raison = f"Basé sur votre genre préféré: {genre_pref}"
            score += 3
        if livre.get('note_moyenne', 0) >= 4:
            score += 2
            if not raison:
                raison = "Très bien noté"
        if score > 0:
            recommandations.append({'livre': livre, 'raison': raison, 'score': score})
    
    recommandations.sort(key=lambda x: x['score'], reverse=True)
    return jsonify({'recommendations': recommandations[:5]})

# STATISTIQUES
@app.route('/api/stats/bibliotheque', methods=['GET'])
def get_bibliotheque_stats():
    data = load_data()
    livres = data['livres']
    avis_list = data['avis']
    preferences = data['preferences']
    
    total_livres = len(livres)
    livres_disponibles = sum(1 for l in livres if l.get('exemplaires_disponibles', 0) > 0)
    notes = [a.get('note', 0) for a in avis_list]
    note_moyenne_globale = round(sum(notes) / len(notes), 2) if notes else 0
    
    par_genre = {}
    for livre in livres:
        genre = livre.get('genre', 'Autre')
        par_genre[genre] = par_genre.get(genre, 0) + 1
    
    genres_preferes = {}
    for pref in preferences:
        genre = pref.get('genre_prefere')
        if genre:
            genres_preferes[genre] = genres_preferes.get(genre, 0) + 1
    
    return jsonify({
        'total_livres': total_livres,
        'livres_disponibles': livres_disponibles,
        'total_avis': len(avis_list),
        'total_utilisateurs': len(data.get('utilisateurs', [])),
        'note_moyenne_globale': note_moyenne_globale,
        'par_genre': par_genre,
        'genres_preferes': genres_preferes
    })

# EXPORT CSV
@app.route('/api/export/livres', methods=['GET'])
def export_livres_csv():
    data = load_data()
    output = io.StringIO()
    fieldnames = ['id', 'titre', 'auteur', 'genre', 'annee_publication', 'nb_pages', 'nb_avis', 'note_moyenne']
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    for livre in data['livres']:
        writer.writerow({k: livre.get(k, '') for k in fieldnames})
    output.seek(0)
    return send_file(io.BytesIO(output.getvalue().encode('utf-8-sig')), mimetype='text/csv', as_attachment=True, download_name=f'livres_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv')

@app.route('/api/export/avis', methods=['GET'])
def export_avis_csv():
    data = load_data()
    output = io.StringIO()
    fieldnames = ['id', 'livre_id', 'utilisateur', 'note', 'commentaire', 'date']
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    for avis in data['avis']:
        writer.writerow({k: avis.get(k, '') for k in fieldnames})
    output.seek(0)
    return send_file(io.BytesIO(output.getvalue().encode('utf-8-sig')), mimetype='text/csv', as_attachment=True, download_name=f'avis_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv')

# DÉMO
@app.route('/api/demo/init', methods=['POST'])
def init_demo_data():
    # Charge les données depuis donner.json directement
    if os.path.exists(DATA_FILE):
        return jsonify({'message': 'Les données existent déjà. Utilisez /api/reset pour réinitialiser.'})
    return jsonify({'message': 'Veuillez placer le fichier donner.json dans le dossier'}), 400

@app.route('/api/reset', methods=['POST'])
def reset_all_data():
    save_data({'livres': [], 'avis': [], 'preferences': [], 'utilisateurs': []})
    return jsonify({'message': 'Données réinitialisées'})

@app.route('/api/health', methods=['GET'])
def health_check():
    data = load_data()
    return jsonify({
        'status': 'OK',
        'livres': len(data['livres']),
        'avis': len(data['avis']),
        'preferences': len(data['preferences']),
        'utilisateurs': len(data.get('utilisateurs', []))
    })

if __name__ == '__main__':
    if not os.path.exists(DATA_FILE):
        save_data({'livres': [], 'avis': [], 'preferences': [], 'utilisateurs': []})
    
    print("\n" + "="*50)
    print("📚 LibraVerse API démarrée")
    print("="*50)
    print(f"📄 Fichier de données: {DATA_FILE}")
    print(f"🌐 Page web: http://localhost:5000")
    print("="*50 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
