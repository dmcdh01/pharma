# CDH Pharmacy POS System

A complete, fast, modern, and intelligent Pharmacy Billing and Inventory Assistant software built with Flask, SQLite, and vanilla JavaScript.

## 🚀 Features

### 🧠 Smart Search Engine
- **AI-like Medicine Search**: Search across name, generic, company, strength, package size
- **Multi-word Partial Matching**: "parace square" → matches Paracetamol by Square
- **Fuzzy Tolerance**: Handles space/hyphen/case variations
- **Relevance Ranking**: Shows most relevant results first

### 🛒 Controlled Add-to-Cart Flow
- **Pending Item Panel**: Review items before adding to cart
- **Quantity Control**: Adjust quantity with preview
- **Smart Cart Management**: Merge quantities for existing items
- **Error Prevention**: Reduces billing mistakes

### 🧾 80mm POS Receipt Printing
- **Optimized for Rongta RP328**: Perfect 80mm thermal printer support
- **Monospaced Layout**: Clean, professional receipts
- **Smart Labels**: Uses `sortedName` for clean product names
- **Custom Footer**: CDH Pharmacy branding

### 👥 Patient Management
- **Patient Database**: Store and reuse patient information
- **Quick Selection**: Dropdown for existing patients
- **Complete Info**: Name, phone, address, bed no, care of
- **Auto-complete**: Smart form filling

### 📜 Comprehensive Bill History
- **Search & Filter**: By invoice number, patient name, date range
- **Quick Actions**: View, reprint, export invoices
- **Detailed View**: Full invoice breakdown with items
- **CSV Export**: Export filtered results

### 📊 Advanced Analytics & Reports
- **Trending Medicines**: Track popular items (7/30/90 days)
- **Sales Statistics**: Total sales, average bill, patient count
- **Purchase Recommendations**: AI-driven restocking suggestions
- **Performance Insights**: Peak sales days, growth trends

### 💊 Medicine Management
- **Complete Database**: All medicine fields (generic, strength, company, etc.)
- **Smart Filtering**: Filter by company, generic, stock level
- **Bulk Operations**: CSV import/export
- **Stock Tracking**: Visual stock level indicators
- **Sales Analytics**: Track units sold per medicine

## 🔒 Security & Performance Improvements

### Backend Enhancements
- **Input Validation**: Comprehensive data validation and sanitization
- **SQL Injection Protection**: Parameterized queries and input sanitization
- **XSS Prevention**: HTML escaping for all user inputs
- **Error Handling**: Proper HTTP status codes and error messages
- **CORS Support**: Cross-origin request handling
- **Database Indexes**: Optimized queries for better performance
- **Logging**: Comprehensive error logging and monitoring
- **Health Checks**: Application health monitoring endpoint

### Frontend Enhancements
- **Responsive Design**: Improved mobile and tablet experience
- **Accessibility**: ARIA labels and keyboard navigation
- **Error Handling**: Better user feedback for errors
- **Loading States**: Consistent loading indicators
- **Input Validation**: Client-side validation with user feedback

## 🛠️ Technology Stack

| Component | Technology |
|-----------|------------|
| Frontend | HTML5, TailwindCSS, Vanilla JavaScript |
| Backend | Python Flask with CORS support |
| Database | SQLite with optimized indexes |
| Security | Input validation, XSS protection, SQL injection prevention |
| Printing | 80mm POS thermal printer optimized |
| Design | Modern, responsive, accessible |

## 📁 File Structure

```
pharmacy_app/
├── templates/
│   ├── index.html        # Main POS interface
│   ├── invoice.html      # Print-optimized invoice
│   ├── history.html      # Bill history & search
│   ├── reports.html      # Analytics dashboard
│   └── manage.html       # Medicine management
├── static/
│   ├── style.css         # Tailwind + custom styles
│   └── script.js         # Modular JavaScript
├── data/
│   └── medicines.db      # SQLite database
├── app.py                # Flask backend (enhanced)
├── test_app.py           # Application testing script
├── sample_data.py        # Sample data generator
├── requirements.txt      # Python dependencies
└── README.md             # This file
```

## 🚀 Quick Start

### Prerequisites
- Python 3.7+ 
- Web browser (Chrome, Firefox, Edge, Safari)
- Optional: 80mm thermal printer for receipts

### Installation

1. **Clone or download the project**
   ```bash
   cd pharmacy_app
   ```

2. **Install Python dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the application**
   ```bash
   python app.py
   ```

4. **Test the application** (optional)
   ```bash
   python test_app.py
   ```

5. **Access the application**
   Open your browser and go to: `http://localhost:5000`

## 🔧 Configuration

### Database Setup
The application automatically creates the database and tables on first run. To populate with sample data:

```bash
python sample_data.py
```

### Security Settings
- Input validation is enabled by default
- CORS is enabled for cross-origin requests
- All user inputs are sanitized to prevent XSS attacks

### Performance Optimization
- Database indexes are automatically created
- Pagination is implemented for large datasets
- Search queries are optimized with relevance scoring

## 📊 API Endpoints

### Core Endpoints
- `GET /` - Main POS interface
- `GET /health` - Health check endpoint
- `GET /api/search_medicines?q=<query>` - Medicine search
- `POST /api/save_invoice` - Save invoice
- `GET /api/patients` - Get all patients

### Management Endpoints
- `GET /api/medicines` - Get medicines (with pagination)
- `POST /api/save_medicine` - Add/update medicine
- `DELETE /api/delete_medicine/<id>` - Delete medicine

### Reports Endpoints
- `GET /api/reports/trending?days=<days>` - Trending medicines
- `GET /api/reports/stats?days=<days>` - Sales statistics

## 🐛 Troubleshooting

### Common Issues

1. **Application won't start**
   - Check if port 5000 is available
   - Ensure all dependencies are installed
   - Check Python version (3.7+ required)

2. **Database errors**
   - Delete `data/medicines.db` and restart
   - Run `python sample_data.py` to recreate sample data

3. **Search not working**
   - Check browser console for JavaScript errors
   - Ensure the backend is running on localhost:5000

4. **Printing issues**
   - Check printer settings
   - Ensure 80mm thermal printer is connected
   - Try different browsers (Chrome recommended)

### Testing
Run the test script to verify everything is working:
```bash
python test_app.py
```

## 🔄 Recent Updates

### v2.0.0 - Security & Performance Release
- ✅ Added comprehensive input validation and sanitization
- ✅ Implemented SQL injection protection
- ✅ Added XSS prevention measures
- ✅ Enhanced error handling with proper HTTP status codes
- ✅ Added CORS support for cross-origin requests
- ✅ Optimized database with indexes for better performance
- ✅ Improved responsive design for mobile devices
- ✅ Added accessibility features (ARIA labels, keyboard navigation)
- ✅ Enhanced user feedback and error messages
- ✅ Added health check endpoint for monitoring
- ✅ Implemented comprehensive logging

## 📝 License

This project is open source and available under the MIT License.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📞 Support

For support or questions, please check the troubleshooting section above or create an issue in the repository.