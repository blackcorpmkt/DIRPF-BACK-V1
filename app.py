from flask import Flask, render_template, jsonify, request
import requests
import os
import random

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key")

API_TOKEN = "261207b9-0ec2-468a-ac04-f9d38a51da88"
API_BASE_URL = "https://api.amnesiatecnologia.rocks/"

def generate_fake_email(nome):
    primeiro_nome = nome.split()[0].lower() if nome else "usuario"
    primeiro_nome = ''.join(c for c in primeiro_nome if c.isalpha())
    numeros = random.randint(100, 9999)
    dominio = random.choice(["@outlook.com", "@hotmail.com"])
    return f"{primeiro_nome}{numeros}{dominio}"

def generate_fake_phone():
    ddd = random.choice(["11", "21", "31", "41", "51", "61", "71", "81", "85", "19"])
    numero = random.randint(900000000, 999999999)
    return f"{ddd}{numero}"

@app.route('/<cpf>')
def index(cpf):
    cpf_limpo = ''.join(filter(str.isdigit, cpf))
    return render_template('index.html', cpf=cpf_limpo)

@app.route('/api/consulta/<cpf>')
def consultar_cpf(cpf):
    cpf_limpo = ''.join(filter(str.isdigit, cpf))
    
    try:
        response = requests.get(
            API_BASE_URL,
            params={
                'token': API_TOKEN,
                'cpf': cpf_limpo
            },
            timeout=30
        )
        response.raise_for_status()
        data = response.json()
        
        if 'DADOS' in data:
            dados = data['DADOS']
            return jsonify({
                'nome': dados.get('nome', ''),
                'cpf': dados.get('cpf', cpf_limpo),
                'nascimento': dados.get('data_nascimento', ''),
                'mae': dados.get('nome_mae', '')
            })
        else:
            return jsonify({'error': 'Dados não encontrados'}), 404
    except requests.exceptions.RequestException as e:
        return jsonify({'error': str(e)}), 500

@app.route('/')
def home():
    return render_template('sem_cpf.html')

@app.route('/checkout')
def checkout():
    nome = request.args.get('nome', '')
    cpf = request.args.get('cpf', '')
    valor = request.args.get('valor', '85.14')
    return render_template('checkout.html', nome=nome, cpf=cpf, valor=valor)

@app.route('/api/pix/create', methods=['POST'])
def create_pix():
    try:
        from blackcat_gateway import create_blackcat_pix
        import logging
        logger = logging.getLogger(__name__)
        
        data = request.get_json()
        nome = data.get('nome', 'Cliente')
        cpf = data.get('cpf', '')
        telefone = data.get('telefone', '')
        
        logger.info(f"[PIX CREATE] Dados recebidos - Nome: {nome}, CPF: {cpf}, Telefone da URL: '{telefone}'")
        
        fake_email = generate_fake_email(nome)
        
        if telefone and telefone.strip():
            phone_to_use = ''.join(filter(str.isdigit, telefone))
            logger.info(f"[PIX CREATE] Usando telefone da URL: {phone_to_use}")
        else:
            phone_to_use = generate_fake_phone()
            logger.info(f"[PIX CREATE] Telefone da URL vazio, gerando fake: {phone_to_use}")
        
        result = create_blackcat_pix(
            customer_name=nome,
            customer_email=fake_email,
            customer_cpf=cpf,
            customer_phone=phone_to_use,
            amount=85.14,
            description="Curso IA do Futuro"
        )
        
        return jsonify(result)
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/pix/status/<transaction_id>')
def check_pix_status(transaction_id):
    try:
        from blackcat_gateway import check_blackcat_status
        result = check_blackcat_status(transaction_id)
        return jsonify(result)
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
