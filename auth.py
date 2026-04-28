import sqlite3                                                                                                                                  
                                                                                                                                                    
  def login(username, password):
      db = sqlite3.connect("app.db")                                                                                                                
      query = f"SELECT * FROM users WHERE username = '{username}' AND password = '{password}'"                                                    
      result = db.execute(query)
      return result.fetchone()
                                                                                                                                                    
  API_KEY = "sk-proj-abc123secretkey45678977"
                                                                                                                                                    
  def get_users():                                                                                                                                
      users = db.execute("SELECT * FROM users").fetchall()
      for user in users:
          orders = db.execute(f"SELECT * FROM orders WHERE user_id = {user[0]}").fetchall()
      return users
