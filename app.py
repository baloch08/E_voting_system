from flask import Flask, request, redirect, url_for, render_template, session
import mysql.connector
from datetime import timedelta

# data base configuration

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root', 
    'password': 'umair', 
    'database': 'e_voting' 
}

app = Flask(__name__)

app.secret_key = 'a_very_secret_and_complex_key_for_session_management' 
app.permanent_session_lifetime = timedelta(minutes=30)
app.config['TEMPLATES_AUTO_RELOAD'] = True


#  DATABASE CONNECTION 

def get_db_connection():
    """Attempts to connect to the MySQL database."""
    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        return connection
    except mysql.connector.Error as err:
        print(f"--- DATABASE CONNECTION ERROR ---")
        print(f"Failed to connect to MySQL: {err}")
        print(f"Check your DB_CONFIG credentials: {DB_CONFIG}")
        return None

def verify_and_mark_voter(cnic):
    """
    Checks if CNIC exists AND hasn't voted. 
    If valid, it marks the voter as used and returns the voter's name.
    Returns the name (string) on success, or None on failure.
    """
    connection = get_db_connection()
    if connection is None:
        return None

    cursor = connection.cursor(buffered=True) 
    
    try:
        # 1. SELECT and check eligibility
        select_query = "SELECT voter_name FROM voters WHERE cnic_number = %s AND has_voted = 0"
        cursor.execute(select_query, (cnic,))
        result = cursor.fetchone() 
        
        if result:
            voter_name = result[0]

            # 2. UPDATE: Mark as voted immediately
            update_query = "UPDATE voters SET has_voted = 1 WHERE cnic_number = %s"
            cursor.execute(update_query, (cnic,))
            connection.commit()
            
            # 3. Store in session
            session.permanent = True
            session['cnic'] = cnic
            session['name'] = voter_name
            
            print(f"SUCCESS: Voter {voter_name} verified and marked as Voted.")
            return voter_name
        else:
            print(f"FAILURE: CNIC {cnic} failed verification (not found or already voted).")
            return None
            
    except mysql.connector.Error as err:
        print(f"Database operation error: {err}")
        connection.rollback()
        return None
        
    finally:
        cursor.close()
        connection.close()

def update_candidate_vote(candidate_name):
    """Increments the vote count for the selected candidate using a case-insensitive check."""
    connection = get_db_connection()
    if connection is None:
        return False
        
    cursor = connection.cursor()
    
    try:
        # Using LOWER() on both sides of the comparison to force a match
        update_query = (
            "UPDATE candidates "
            "SET total_votes = total_votes + 1 "
            "WHERE LOWER(candidate_name) = LOWER(%s)"
        )
        
        print(f"VOTE DEBUG: Attempting case-insensitive update for candidate: '{candidate_name}'")
        
        cursor.execute(update_query, (candidate_name,))
        
        rows_affected = cursor.rowcount
        print(f"VOTE DEBUG: Rows affected by UPDATE: {rows_affected}") 
        
        if rows_affected > 0:
            connection.commit()
            print(f"VOTE SUCCESS: 1 vote cast for {candidate_name}.")
            return True
        else:
            print(f"VOTE ERROR: Candidate '{candidate_name}' not found or update failed.")
            connection.rollback()
            return False
            
    except mysql.connector.Error as err:
        print(f"VOTE ERROR: Failed to cast vote: {err}")
        connection.rollback()
        return False
        
    finally:
        cursor.close()
        connection.close()

def get_vote_results():
    """Fetches the current vote count for all candidates, ordered by votes DESC."""
    connection = get_db_connection()
    if connection is None:
        return []

    # Use dictionary=True to get results as dictionaries
    cursor = connection.cursor(dictionary=True) 
    
    try:
        select_query = "SELECT candidate_name, total_votes FROM candidates ORDER BY total_votes DESC"
        cursor.execute(select_query)
        results = cursor.fetchall()
        
        print(f"ADMIN DEBUG: Results retrieved from DB: {results}") 
        
        return results
        
    except mysql.connector.Error as err:
        print(f"ADMIN ERROR: Failed to fetch results: {err}")
        return []
        
    finally:
        cursor.close()
        connection.close()



# FLASK ROUTES 

@app.route('/')
def index():
    """Loads the main welcome screen (index.html)."""
    return render_template('index.html') 

@app.route('/login')
def login_page():
    """Loads the CNIC entry screen (voting-login.html)."""
    return render_template('voting-login.html')

@app.route('/verify', methods=['POST'])
def verify_route():
    """Handles the form submission from the CNIC entry screen."""
    user_cnic = request.form.get('user_cnic')
    
    if not user_cnic:
        return redirect(url_for('login_page'))
    
    voter_name = verify_and_mark_voter(user_cnic)
    
    if voter_name:
        return redirect(url_for('voter_welcome'))
    else:
        return "Verification Failed. Your CNIC is either invalid or you have already cast your vote. <a href='/login'>Try Again</a>"

@app.route('/welcome')
def voter_welcome():
    """Loads the personalised welcome screen for the verified voter."""
    if 'name' not in session:
        return redirect(url_for('login_page')) 

    return render_template('voter_welcome.html', name=session['name'])

@app.route('/vote')
def vote_screen():
    """Loads the actual vote casting screen."""
    if 'cnic' not in session:
        return redirect(url_for('login_page'))
    
    return render_template('vote_casting.html') 

@app.route('/cast', methods=['POST'])
def cast_vote():
    """Handles the form submission, increments vote count, and shows thank you."""
    
    if 'cnic' not in session:
        return redirect(url_for('login_page'))

    selected_candidate = request.form.get('candidate')
    
    if not selected_candidate:
        return "Error: No candidate selected. <a href='/vote'>Try Again</a>"
        
    # Update the candidates table
    success = update_candidate_vote(selected_candidate)
    
    # Clear the session after successful voting
    session.pop('cnic', None)
    session.pop('name', None)

    if success:
        return render_template('thank_you.html') 
    else:
        return "Error: Could not finalize vote. Database error occurred."



#  FLASK ROUTES 

@app.route('/admin_login', methods=['GET', 'POST'])
def admin_login():
    """Handles Admin Login."""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
       
        if username == 'admin' and password == 'adminpass': 
            session['admin_logged_in'] = True
            return redirect(url_for('admin_dashboard'))
        else:
            return render_template('admin_login.html', error="Invalid Credentials")
            
    return render_template('admin_login.html')

@app.route('/admin')
def admin_dashboard():
    """Displays the vote results, requires admin login, and calculates winner status."""
    
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))

    
    results = get_vote_results()
    
    # START NEW WINNER/TIE/LOSER LOGIC 
    max_votes = 0
    if results:
        
        max_votes = results[0]['total_votes'] 

    
    winner_count = 0
    if max_votes > 0:
        for candidate in results:
            if candidate['total_votes'] == max_votes:
                winner_count += 1
            
    
    for candidate in results:
        candidate_votes = candidate['total_votes']
        
        # Case 1: No votes 
        if max_votes == 0:
            candidate['status'] = 'No Votes Cast'
            candidate['highlight_class'] = ''
            
        # Case 2: Clear Winner
        elif winner_count == 1 and candidate_votes == max_votes:
            candidate['status'] = 'WINNER'
            candidate['highlight_class'] = 'winning-row'
            
        # Case 3: Tie 
        elif winner_count > 1 and candidate_votes == max_votes:
            candidate['status'] = 'TIE'
            candidate['highlight_class'] = 'tie-row' 
            
        # Case 4: Loser 
        else:
            candidate['status'] = 'Loser'
            candidate['highlight_class'] = 'loser-row' 
            
   

    return render_template('admin_dashboard.html', results=results)

@app.route('/admin_logout')
def admin_logout():
    """Clears the admin session."""
    session.pop('admin_logged_in', None)
    return redirect(url_for('admin_login'))


if __name__ == '__main__':
    print("\n--- Starting Flask Web Server ---")
    print("Go to http://127.0.0.1:5000/ in your browser.")
    print("Go to http://127.0.0.1:5000/admin_login for the results.")
    app.run(debug=True)