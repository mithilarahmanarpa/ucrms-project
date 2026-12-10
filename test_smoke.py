from app import create_app, db

def test_health_and_home():
    app=create_app({'TESTING':True,'SQLALCHEMY_DATABASE_URI':'sqlite://'})
    with app.app_context(): db.create_all()
    c=app.test_client()
    assert c.get('/health').json == {'status':'ok'}
    assert c.get('/').status_code == 200
