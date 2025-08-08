from flask import Flask, render_template, request, jsonify, send_file
import sqlite3
import json
from datetime import datetime, timedelta
import re
from collections import defaultdict
import os
import logging
from werkzeug.exceptions import HTTPException
import html

app = Flask(__name__)
# CORS support - will be enabled if flask_cors is available
try:
    from flask_cors import CORS
    CORS(app)
except ImportError:
    # Add basic CORS headers manually
    @app.after_request
    def after_request(response):
        response.headers.add('Access-Control-Allow-Origin', '*')
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
        response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
        return response

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Database path
DB_PATH = 'data/medicines.db'

def sanitize_input(text):
    """Sanitize user input to prevent XSS and SQL injection"""
    if not text:
        return ""
    return html.escape(str(text).strip())

def validate_medicine_data(data):
    """Validate medicine data before saving"""
    required_fields = ['name', 'price']
    for field in required_fields:
        if not data.get(field):
            return False, f"Missing required field: {field}"
    
    # Validate price is numeric and positive
    try:
        price = float(data.get('price', 0))
        if price < 0:
            return False, "Price must be positive"
    except (ValueError, TypeError):
        return False, "Invalid price format"
    
    return True, ""

def init_db():
    """Initialize the database with required tables and indexes"""
    os.makedirs('data', exist_ok=True)
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Medicines table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS medicines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            strength TEXT,
            generic TEXT,
            sub_generic TEXT,
            dosage_form TEXT,
            company TEXT,
            product_url TEXT,
            package_size TEXT,
            price REAL NOT NULL,
            sortedName TEXT,
            stock_level INTEGER DEFAULT 0,
            times_sold INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create indexes for better performance
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_medicines_name ON medicines(name)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_medicines_generic ON medicines(generic)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_medicines_company ON medicines(company)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_medicines_times_sold ON medicines(times_sold)')
    
    # Patients table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS patients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT,
            address TEXT,
            bed_no TEXT,
            care_of TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_patients_name ON patients(name)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_patients_phone ON patients(phone)')
    
    # Invoices table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS invoices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_number TEXT UNIQUE,
            patient_id INTEGER,
            patient_name TEXT,
            patient_phone TEXT,
            patient_address TEXT,
            patient_bed_no TEXT,
            patient_care_of TEXT,
            subtotal REAL,
            discount REAL DEFAULT 0,
            total REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (patient_id) REFERENCES patients (id)
        )
    ''')
    
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_invoices_number ON invoices(invoice_number)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_invoices_created_at ON invoices(created_at)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_invoices_patient_id ON invoices(patient_id)')
    
    # Invoice items table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS invoice_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_id INTEGER,
            medicine_id INTEGER,
            medicine_name TEXT,
            quantity INTEGER,
            unit_price REAL,
            total_price REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (invoice_id) REFERENCES invoices (id),
            FOREIGN KEY (medicine_id) REFERENCES medicines (id)
        )
    ''')
    
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_invoice_items_invoice_id ON invoice_items(invoice_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_invoice_items_medicine_id ON invoice_items(medicine_id)')
    
    # Usage logs for analytics
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS usage_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            medicine_id INTEGER,
            quantity_sold INTEGER,
            sale_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (medicine_id) REFERENCES medicines (id)
        )
    ''')
    
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_usage_logs_medicine_id ON usage_logs(medicine_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_usage_logs_sale_date ON usage_logs(sale_date)')
    
    conn.commit()
    conn.close()

def get_db_connection():
    """Get database connection with error handling"""
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        return conn
    except sqlite3.Error as e:
        logger.error(f"Database connection error: {e}")
        raise

def clean_search_term(term):
    """Clean and normalize search terms"""
    if not term:
        return ""
    # Remove special characters but keep spaces and alphanumeric
    return re.sub(r'[^\w\s]', ' ', term.lower()).strip()

def calculate_relevance_score(medicine, search_tokens):
    """Calculate relevance score for search results"""
    score = 0
    medicine_text = f"{medicine['name']} {medicine['generic']} {medicine['company']} {medicine['strength']} {medicine['package_size']} {medicine['sortedName']}".lower()
    
    for token in search_tokens:
        if token in medicine_text:
            score += 1
            # Boost score if found in name or sortedName
            if token in medicine['name'].lower() or token in (medicine['sortedName'] or '').lower():
                score += 2
    
    return score

# Error handlers
@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Resource not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    logger.error(f"Internal server error: {error}")
    return jsonify({'error': 'Internal server error'}), 500

@app.errorhandler(Exception)
def handle_exception(e):
    logger.error(f"Unhandled exception: {e}")
    return jsonify({'error': 'An unexpected error occurred'}), 500

@app.route('/')
def index():
    """Main POS interface"""
    return render_template('index.html')

@app.route('/invoice')
def invoice():
    """Invoice printing page"""
    return render_template('invoice.html')

@app.route('/history')
def history():
    """Bill history and reprint"""
    return render_template('history.html')

@app.route('/reports')
def reports():
    """Reports and analytics"""
    return render_template('reports.html')

@app.route('/manage')
def manage():
    """Medicine management"""
    return render_template('manage.html')

@app.route('/api/search_medicines')
def search_medicines():
    """Smart search for medicines with improved error handling"""
    try:
        query = sanitize_input(request.args.get('q', ''))
        if not query:
            return jsonify([])
        
        search_tokens = clean_search_term(query).split()
        if not search_tokens:
            return jsonify([])
        
        conn = get_db_connection()
        
        # Build dynamic SQL query for fuzzy search
        sql_conditions = []
        params = []
        
        for token in search_tokens:
            token_param = f"%{token}%"
            condition = """(
                name LIKE ? OR 
                generic LIKE ? OR 
                company LIKE ? OR 
                strength LIKE ? OR 
                package_size LIKE ? OR 
                sortedName LIKE ?
            )"""
            sql_conditions.append(condition)
            params.extend([token_param] * 6)
        
        sql = f"""
            SELECT * FROM medicines 
            WHERE {' AND '.join(sql_conditions)}
            ORDER BY times_sold DESC, name ASC
            LIMIT 20
        """
        
        medicines = conn.execute(sql, params).fetchall()
        conn.close()
        
        # Calculate relevance scores and sort
        results = []
        for medicine in medicines:
            medicine_dict = dict(medicine)
            score = calculate_relevance_score(medicine_dict, search_tokens)
            medicine_dict['relevance_score'] = score
            results.append(medicine_dict)
        
        # Sort by relevance score (descending)
        results.sort(key=lambda x: x['relevance_score'], reverse=True)
        
        return jsonify(results)
    
    except Exception as e:
        logger.error(f"Search error: {e}")
        return jsonify({'error': 'Search failed'}), 500

@app.route('/api/patients')
def get_patients():
    """Get all patients for dropdown with error handling"""
    try:
        conn = get_db_connection()
        patients = conn.execute("""
            SELECT DISTINCT name, phone, address, bed_no, care_of 
            FROM patients 
            ORDER BY name ASC
        """).fetchall()
        conn.close()
        
        return jsonify([dict(p) for p in patients])
    
    except Exception as e:
        logger.error(f"Error fetching patients: {e}")
        return jsonify({'error': 'Failed to fetch patients'}), 500

@app.route('/api/save_invoice', methods=['POST'])
def save_invoice():
    """Save invoice and return invoice ID with validation"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        # Validate required fields
        if not data.get('items') or len(data.get('items', [])) == 0:
            return jsonify({'error': 'No items in invoice'}), 400
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        try:
            # Generate invoice number
            last_invoice = cursor.execute("SELECT MAX(id) as max_id FROM invoices").fetchone()
            invoice_number = f"INV-{(last_invoice['max_id'] or 0) + 1:06d}"
            
            # Sanitize and save patient if new
            patient_data = data.get('patient', {})
            patient_id = None
            if patient_data.get('name'):
                cursor.execute("""
                    INSERT OR IGNORE INTO patients (name, phone, address, bed_no, care_of)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    sanitize_input(patient_data.get('name')),
                    sanitize_input(patient_data.get('phone')),
                    sanitize_input(patient_data.get('address')),
                    sanitize_input(patient_data.get('bed_no')),
                    sanitize_input(patient_data.get('care_of'))
                ))
                
                # Get patient ID
                patient_id = cursor.execute("""
                    SELECT id FROM patients WHERE name = ? AND phone = ? AND address = ?
                """, (
                    sanitize_input(patient_data.get('name')),
                    sanitize_input(patient_data.get('phone')),
                    sanitize_input(patient_data.get('address'))
                )).fetchone()
                if patient_id:
                    patient_id = patient_id['id']
            
            # Validate totals
            subtotal = float(data.get('subtotal', 0))
            discount = float(data.get('discount', 0))
            total = float(data.get('total', 0))
            
            if subtotal < 0 or discount < 0 or total < 0:
                return jsonify({'error': 'Invalid amounts'}), 400
            
            # Save invoice
            cursor.execute("""
                INSERT INTO invoices (
                    invoice_number, patient_id, patient_name, patient_phone, 
                    patient_address, patient_bed_no, patient_care_of,
                    subtotal, discount, total
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                invoice_number,
                patient_id,
                sanitize_input(patient_data.get('name')),
                sanitize_input(patient_data.get('phone')),
                sanitize_input(patient_data.get('address')),
                sanitize_input(patient_data.get('bed_no')),
                sanitize_input(patient_data.get('care_of')),
                subtotal,
                discount,
                total
            ))
            
            invoice_id = cursor.lastrowid
            
            # Save invoice items and update medicine stats
            for item in data.get('items', []):
                if not item.get('id') or not item.get('quantity') or not item.get('price'):
                    continue
                
                cursor.execute("""
                    INSERT INTO invoice_items (
                        invoice_id, medicine_id, medicine_name, quantity, unit_price, total_price
                    ) VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    invoice_id,
                    item.get('id'),
                    sanitize_input(item.get('name')),
                    int(item.get('quantity')),
                    float(item.get('price')),
                    float(item.get('total'))
                ))
                
                # Update medicine usage stats
                cursor.execute("""
                    UPDATE medicines 
                    SET times_sold = times_sold + ? 
                    WHERE id = ?
                """, (int(item.get('quantity')), item.get('id')))
                
                # Log usage for analytics
                cursor.execute("""
                    INSERT INTO usage_logs (medicine_id, quantity_sold)
                    VALUES (?, ?)
                """, (item.get('id'), int(item.get('quantity'))))
            
            conn.commit()
            
            return jsonify({
                'success': True,
                'invoice_id': invoice_id,
                'invoice_number': invoice_number
            })
        
        except Exception as e:
            conn.rollback()
            logger.error(f"Database error in save_invoice: {e}")
            return jsonify({'error': 'Failed to save invoice'}), 500
        
        finally:
            conn.close()
    
    except Exception as e:
        logger.error(f"Error in save_invoice: {e}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/get_invoice/<int:invoice_id>')
def get_invoice(invoice_id):
    """Get invoice details for printing/viewing with validation"""
    try:
        if not invoice_id or invoice_id <= 0:
            return jsonify({'error': 'Invalid invoice ID'}), 400
        
        conn = get_db_connection()
        
        # Get invoice details
        invoice = conn.execute("""
            SELECT * FROM invoices WHERE id = ?
        """, (invoice_id,)).fetchone()
        
        if not invoice:
            conn.close()
            return jsonify({'error': 'Invoice not found'}), 404
        
        # Get invoice items
        items = conn.execute("""
            SELECT * FROM invoice_items WHERE invoice_id = ?
        """, (invoice_id,)).fetchall()
        
        conn.close()
        
        return jsonify({
            'invoice': dict(invoice),
            'items': [dict(item) for item in items]
        })
    
    except Exception as e:
        logger.error(f"Error fetching invoice {invoice_id}: {e}")
        return jsonify({'error': 'Failed to fetch invoice'}), 500

@app.route('/api/search_invoices')
def search_invoices():
    """Search invoices by various criteria with validation"""
    try:
        query = sanitize_input(request.args.get('q', ''))
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        conn = get_db_connection()
        
        sql = "SELECT * FROM invoices WHERE 1=1"
        params = []
        
        if query:
            sql += " AND (invoice_number LIKE ? OR patient_name LIKE ?)"
            params.extend([f"%{query}%", f"%{query}%"])
        
        if start_date:
            sql += " AND date(created_at) >= ?"
            params.append(start_date)
        
        if end_date:
            sql += " AND date(created_at) <= ?"
            params.append(end_date)
        
        sql += " ORDER BY created_at DESC LIMIT 100"
        
        invoices = conn.execute(sql, params).fetchall()
        conn.close()
        
        return jsonify([dict(inv) for inv in invoices])
    
    except Exception as e:
        logger.error(f"Error searching invoices: {e}")
        return jsonify({'error': 'Failed to search invoices'}), 500

@app.route('/api/medicines')
def get_medicines():
    """Get all medicines for management with pagination"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 50, type=int)
        offset = (page - 1) * per_page
        
        conn = get_db_connection()
        
        # Get total count
        total = conn.execute("SELECT COUNT(*) as count FROM medicines").fetchone()['count']
        
        # Get medicines with pagination
        medicines = conn.execute("""
            SELECT * FROM medicines 
            ORDER BY name ASC
            LIMIT ? OFFSET ?
        """, (per_page, offset)).fetchall()
        
        conn.close()
        
        return jsonify({
            'medicines': [dict(m) for m in medicines],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': total,
                'pages': (total + per_page - 1) // per_page
            }
        })
    
    except Exception as e:
        logger.error(f"Error fetching medicines: {e}")
        return jsonify({'error': 'Failed to fetch medicines'}), 500

@app.route('/api/save_medicine', methods=['POST'])
def save_medicine():
    """Add or update medicine with validation"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        # Validate medicine data
        is_valid, error_msg = validate_medicine_data(data)
        if not is_valid:
            return jsonify({'error': error_msg}), 400
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        try:
            if data.get('id'):
                # Update existing
                cursor.execute("""
                    UPDATE medicines SET
                        name = ?, strength = ?, generic = ?, sub_generic = ?,
                        dosage_form = ?, company = ?, product_url = ?,
                        package_size = ?, price = ?, sortedName = ?, stock_level = ?,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (
                    sanitize_input(data.get('name')), 
                    sanitize_input(data.get('strength')), 
                    sanitize_input(data.get('generic')),
                    sanitize_input(data.get('sub_generic')), 
                    sanitize_input(data.get('dosage_form')), 
                    sanitize_input(data.get('company')),
                    sanitize_input(data.get('product_url')), 
                    sanitize_input(data.get('package_size')), 
                    float(data.get('price')),
                    sanitize_input(data.get('sortedName')), 
                    int(data.get('stock_level', 0)), 
                    data.get('id')
                ))
            else:
                # Insert new
                cursor.execute("""
                    INSERT INTO medicines (
                        name, strength, generic, sub_generic, dosage_form,
                        company, product_url, package_size, price, sortedName, stock_level
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    sanitize_input(data.get('name')), 
                    sanitize_input(data.get('strength')), 
                    sanitize_input(data.get('generic')),
                    sanitize_input(data.get('sub_generic')), 
                    sanitize_input(data.get('dosage_form')), 
                    sanitize_input(data.get('company')),
                    sanitize_input(data.get('product_url')), 
                    sanitize_input(data.get('package_size')), 
                    float(data.get('price')),
                    sanitize_input(data.get('sortedName')), 
                    int(data.get('stock_level', 0))
                ))
            
            conn.commit()
            return jsonify({'success': True})
        
        except Exception as e:
            conn.rollback()
            logger.error(f"Database error in save_medicine: {e}")
            return jsonify({'error': 'Failed to save medicine'}), 500
        
        finally:
            conn.close()
    
    except Exception as e:
        logger.error(f"Error in save_medicine: {e}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/delete_medicine/<int:medicine_id>', methods=['DELETE'])
def delete_medicine(medicine_id):
    """Delete medicine with validation"""
    try:
        if not medicine_id or medicine_id <= 0:
            return jsonify({'error': 'Invalid medicine ID'}), 400
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        try:
            # Check if medicine exists
            medicine = cursor.execute("SELECT id FROM medicines WHERE id = ?", (medicine_id,)).fetchone()
            if not medicine:
                return jsonify({'error': 'Medicine not found'}), 404
            
            cursor.execute("DELETE FROM medicines WHERE id = ?", (medicine_id,))
            conn.commit()
            return jsonify({'success': True})
        
        except Exception as e:
            conn.rollback()
            logger.error(f"Database error in delete_medicine: {e}")
            return jsonify({'error': 'Failed to delete medicine'}), 500
        
        finally:
            conn.close()
    
    except Exception as e:
        logger.error(f"Error in delete_medicine: {e}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/reports/trending')
def get_trending_medicines():
    """Get trending medicines for given period with validation"""
    try:
        days = request.args.get('days', 7, type=int)
        if days <= 0 or days > 365:
            return jsonify({'error': 'Invalid days parameter'}), 400
        
        conn = get_db_connection()
        
        trending = conn.execute("""
            SELECT 
                m.name, m.sortedName, m.company, m.generic,
                SUM(ul.quantity_sold) as total_sold,
                COUNT(DISTINCT ul.sale_date) as days_sold
            FROM usage_logs ul
            JOIN medicines m ON ul.medicine_id = m.id
            WHERE ul.sale_date >= datetime('now', '-{} days')
            GROUP BY m.id
            ORDER BY total_sold DESC
            LIMIT 20
        """.format(days)).fetchall()
        
        conn.close()
        
        return jsonify([dict(item) for item in trending])
    
    except Exception as e:
        logger.error(f"Error fetching trending medicines: {e}")
        return jsonify({'error': 'Failed to fetch trending data'}), 500

@app.route('/api/reports/stats')
def get_sales_stats():
    """Get sales statistics with validation"""
    try:
        days = request.args.get('days', 30, type=int)
        if days <= 0 or days > 365:
            return jsonify({'error': 'Invalid days parameter'}), 400
        
        conn = get_db_connection()
        
        stats = conn.execute("""
            SELECT 
                COUNT(*) as total_invoices,
                SUM(total) as total_sales,
                AVG(total) as average_bill,
                COUNT(DISTINCT patient_name) as unique_patients
            FROM invoices
            WHERE created_at >= datetime('now', '-{} days')
        """.format(days)).fetchone()
        
        # Top medicines
        top_medicines = conn.execute("""
            SELECT 
                m.name, m.sortedName,
                SUM(ii.quantity) as total_quantity,
                SUM(ii.total_price) as total_revenue
            FROM invoice_items ii
            JOIN invoices i ON ii.invoice_id = i.id
            JOIN medicines m ON ii.medicine_id = m.id
            WHERE i.created_at >= datetime('now', '-{} days')
            GROUP BY m.id
            ORDER BY total_quantity DESC
            LIMIT 10
        """.format(days)).fetchall()
        
        conn.close()
        
        return jsonify({
            'stats': dict(stats) if stats else {},
            'top_medicines': [dict(item) for item in top_medicines]
        })
    
    except Exception as e:
        logger.error(f"Error fetching sales stats: {e}")
        return jsonify({'error': 'Failed to fetch sales statistics'}), 500

@app.route('/health')
def health_check():
    """Health check endpoint"""
    try:
        conn = get_db_connection()
        conn.execute("SELECT 1").fetchone()
        conn.close()
        return jsonify({'status': 'healthy', 'database': 'connected'})
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return jsonify({'status': 'unhealthy', 'error': str(e)}), 500

if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)