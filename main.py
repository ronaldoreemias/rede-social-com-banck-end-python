from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
import psycopg2
import psycopg2
from psycopg2.extras import RealDictCursor
from flask import Flask, request, jsonify
import os
from datetime import timedelta
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from datetime import datetime
import base64

# Configuração inicial
sistema = Flask(__name__)
sistema.secret_key = os.environ.get('FLASK_SECRET_KEY', 'fallback-secret-key-aula2025')
sistema.config['PERMANENT_SESSION_LIFETIME'] = timedelta(minutes=30)

# Registrar o filtro b64encode
sistema.jinja_env.filters['b64encode'] = lambda x: base64.b64encode(x).decode('utf-8')


# Função de conexão com o banco de dados
def conecta_db():
    try:
        print("Tentando conectar ao banco de dados...")
        conecta = psycopg2.connect(
            host=os.environ.get('DB_HOST', 'localhost'),
            database=os.environ.get('DB_NAME', 'postgres'),
            user=os.environ.get('DB_USER', 'postgres'),
            password=os.environ.get('DB_PASSWORD', 'Dhante')
        )
        print("Conexão estabelecida com sucesso!")
        return conecta
    except psycopg2.Error as e:
        print(f"ERRO ao conectar ao banco de dados:")
        print(f"Detalhes do erro: {e}")
        print(f"Configurações utilizadas:")
        print(f"Host: {os.environ.get('DB_HOST', 'localhost')}")
        print(f"Database: {os.environ.get('DB_NAME', 'postgres')}")
        print(f"User: {os.environ.get('DB_USER', 'postgres')}")
        return None

# Proteção de rota
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'logged_in' not in session:
            flash('Por favor, faça login para acessar esta página.', 'erro')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

@sistema.route("/login", methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('usuario')
        password = request.form.get('senha')
        
        print(f"Tentativa de login - Usuário: {username}")  # Debug 1

        if not username or not password:
            flash('Preencha todos os campos.', 'erro')
            return render_template('login.html')

        conexao = conecta_db()
        if not conexao:
            print("Falha na conexão com o banco")  # Debug 2
            flash('Erro ao conectar ao banco de dados.', 'erro')
            return render_template('login.html')

        try:
            with conexao.cursor() as cursor:
                cursor.execute("SELECT * FROM aluno WHERE usuario = %s", (username,))
                user = cursor.fetchone()
                print(f"Resultado da consulta: {user}")  # Debug 3
                
                if user:
                    print(f"Senha hash do banco: {user[6]}")  # Debug 4
                    senha_valida = check_password_hash(user[6], password)
                    print(f"Resultado da validação da senha: {senha_valida}")  # Debug 5
                
                if user and check_password_hash(user[6], password):  # índice 6 é a senha
                    session.permanent = True
                    session['logged_in'] = True
                    session['nome'] = user[1]      # nome
                    session['curso'] = user[9]     # curso (índice 9 - último campo)
                    session['user_id'] = user[0]   # id
                    flash('Login realizado com sucesso!', 'sucesso')
                    return redirect(url_for('homepage'))
                else:
                    print("Usuário não encontrado ou senha incorreta")  # Debug 7
                    flash('Usuário ou senha incorretos.', 'erro')
        except Exception as e:
            print(f"Erro detalhado na autenticação: {str(e)}")  # Debug 8
            flash("Erro durante a autenticação.", 'erro')
        finally:
            conexao.close()

    return render_template('login.html')

@sistema.route("/", methods=["GET"])
@login_required
def homepage():
    try:
        conexao = conecta_db()
        if not conexao:
            return "Erro ao conectar ao banco de dados", 500

        try:
            # Cursor para carregar as postagens
            with conexao.cursor() as cursor:
                cursor.execute("""
                    SELECT 
                        postagens.postagens, 
                        postagens.postagens_id, 
                        postagens.data, 
                        postagens.hora, 
                        aluno.nome,
                        aluno.foto AS foto_perfil,  -- Foto de perfil do autor
                        postagens.foto AS foto_postagem,  -- Foto associada à postagem
                        (SELECT COUNT(*) FROM curtidas WHERE curtidas.postagens_id = postagens.postagens_id) AS numero_curtidas,
                        (SELECT COUNT(*) FROM comentarios WHERE comentarios.postagens_id = postagens.postagens_id) AS numero_comentarios,
                        (SELECT ARRAY_AGG(json_build_array(comentarios.comentario, aluno.nome))
                         FROM comentarios
                         JOIN aluno ON comentarios.aluno_id = aluno.aluno_id
                         WHERE comentarios.postagens_id = postagens.postagens_id) AS comentarios_com_nomes
                    FROM postagens
                    JOIN aluno ON postagens.aluno_id = aluno.aluno_id
                    ORDER BY postagens.data DESC, postagens.hora DESC
                """)
                publicacoes = cursor.fetchall()

            # Cursor para carregar a foto do usuário logado
            with conexao.cursor() as cursor_foto:
                cursor_foto.execute("SELECT foto FROM aluno WHERE aluno_id = %s", (session['user_id'],))
                user_foto = cursor_foto.fetchone()
                user_foto_base64 = None
                if user_foto and user_foto[0]:
                    user_foto_base64 = base64.b64encode(user_foto[0]).decode('utf-8')

            # Cursor para carregar os usuários ativos no chat
            with conexao.cursor() as cursor_usuarios:
                cursor_usuarios.execute("""
                    SELECT aluno_id, nome, foto 
                    FROM aluno
                    ORDER BY nome ASC
                """)
                usuarios_chat = cursor_usuarios.fetchall()

                usuarios_formatados = [{
                    'id': usuario[0],
                    'nome': usuario[1],
                    'foto': base64.b64encode(usuario[2]).decode('utf-8') if usuario[2] else None
                } for usuario in usuarios_chat]

        except Exception as e:
            print(f"Erro ao buscar dados: {e}")
            return "Erro ao buscar dados", 500
        finally:
            conexao.close()

        # Renderizar o template com publicações, foto do usuário logado e usuários ativos no chat
        return render_template(
            "home.html",
            publicacoes=publicacoes,
            user_foto=user_foto_base64,
            usuarios_chat=usuarios_formatados
        )

    except Exception as e:
        print(f"Erro inesperado: {e}")
        return "Erro inesperado no servidor", 500



#rota para sair do sistema  
@sistema.route("/logout")
@login_required
def logout():
    session.clear()
    flash('Você foi deslogado.', 'success')
    return redirect(url_for('login'))

@sistema.route("/redefinirSenha")
def redefinir():
    return render_template("redifinirsenha.html")

@sistema.route("/cadastro")
def cadastro():
    return render_template("cadastro.html")
@sistema.route("/developers")
def developers():
    return render_template("developers.html")

@sistema.route("/Grupos")
def Grupos():
    return render_template("Grupos.html")

@sistema.route("/social")
def social():
    return render_template("social.html")


@sistema.route("/newsletters")
def newsletters():
    try:
        conexao = conecta_db()
        if not conexao:
            return "Erro ao conectar ao banco de dados", 500

        try:
            # Cursor para carregar os eventos postados
            with conexao.cursor() as cursor_eventos:
                cursor_eventos.execute("""
                    SELECT evento_id, nome, informacao, custo, data_evento, horario
                    FROM evento
                    ORDER BY data_evento DESC, horario DESC
                """)
                eventos = cursor_eventos.fetchall()

            # Cursor para carregar a foto do usuário logado
            with conexao.cursor() as cursor_foto:
                cursor_foto.execute("SELECT foto FROM aluno WHERE aluno_id = %s", (session['user_id'],))
                user_foto = cursor_foto.fetchone()
                user_foto_base64 = None
                if user_foto and user_foto[0]:
                    user_foto_base64 = base64.b64encode(user_foto[0]).decode('utf-8')

        except Exception as e:
            print(f"Erro ao buscar dados: {e}")
            return "Erro ao buscar dados", 500
        

        finally:
            conexao.close()

        # Renderizar o template com eventos e foto do usuário logado
        return render_template(
            "newsletters.html",
            eventos=eventos,
            user_foto=user_foto_base64
        )

    except Exception as e:
        print(f"Erro inesperado: {e}")
        return "Erro inesperado no servidor", 500


@sistema.route("/Eventos")
def Eventos():
    return render_template("Eventos.html")

@sistema.route("/centralhelp")
def centralhelp():
    return render_template("centralhelp.html")

@sistema.route("/Biblioteca")
def Biblioteca():

    try:
        conexao = conecta_db()
        if not conexao:
            return "Erro ao conectar ao banco de dados", 500

        try:
            # Cursor para carregar as postagens
            with conexao.cursor() as cursor:
                cursor.execute("""
                    SELECT 
                        postagens.postagens, 
                        postagens.postagens_id, 
                        postagens.data, 
                        postagens.hora, 
                        aluno.nome,
                        aluno.foto AS foto_perfil,  -- Foto de perfil do autor
                        postagens.foto AS foto_postagem,  -- Foto associada à postagem
                        (SELECT COUNT(*) FROM curtidas WHERE curtidas.postagens_id = postagens.postagens_id) AS numero_curtidas,
                        (SELECT COUNT(*) FROM comentarios WHERE comentarios.postagens_id = postagens.postagens_id) AS numero_comentarios,
                        (SELECT ARRAY_AGG(json_build_array(comentarios.comentario, aluno.nome))
                         FROM comentarios
                         JOIN aluno ON comentarios.aluno_id = aluno.aluno_id
                         WHERE comentarios.postagens_id = postagens.postagens_id) AS comentarios_com_nomes
                    FROM postagens
                    JOIN aluno ON postagens.aluno_id = aluno.aluno_id
                    ORDER BY postagens.data DESC, postagens.hora DESC
                """)
                publicacoes = cursor.fetchall()

            # Cursor para carregar a foto do usuário logado
            with conexao.cursor() as cursor_foto:
                cursor_foto.execute("SELECT foto FROM aluno WHERE aluno_id = %s", (session['user_id'],))
                user_foto = cursor_foto.fetchone()
                user_foto_base64 = None
                if user_foto and user_foto[0]:
                    user_foto_base64 = base64.b64encode(user_foto[0]).decode('utf-8')

            # Cursor para carregar os usuários ativos no chat
            with conexao.cursor() as cursor_usuarios:
                cursor_usuarios.execute("""
                    SELECT aluno_id, nome, foto 
                    FROM aluno
                    ORDER BY nome ASC
                """)
                usuarios_chat = cursor_usuarios.fetchall()

                usuarios_formatados = [{
                    'id': usuario[0],
                    'nome': usuario[1],
                    'foto': base64.b64encode(usuario[2]).decode('utf-8') if usuario[2] else None
                } for usuario in usuarios_chat]

        except Exception as e:
            print(f"Erro ao buscar dados: {e}")
            return "Erro ao buscar dados", 500
        finally:
            conexao.close()

        # Renderizar o template com publicações, foto do usuário logado e usuários ativos no chat
        return render_template(
            "Biblioteca.html",
            publicacoes=publicacoes,
            user_foto=user_foto_base64,
            usuarios_chat=usuarios_formatados
        )

    except Exception as e:
        print(f"Erro inesperado: {e}")
        return "Erro inesperado no servidor", 500


    

@sistema.route("/sobre")
def sobre():
    return render_template("sobre.html")

@sistema.route("/feedbak")
def feedback():
    return render_template("feedbak.html")

@sistema.route("/cadastrass")
def levarcadastro():
    return render_template("cadastro.html")

#rota de cadastro
@sistema.route("/cadastro2")
def cadastro2():
    if 'cadastro_dados' not in session:
        flash('Por favor, preencha primeiro a etapa 1 do cadastro', 'erro')
        return redirect('/cadastro')
    return render_template("cadastro2.html")


@sistema.route("/cadastrando", methods=["POST"])
def cadastrandousuario():
    try:
        # Validação dos dados da primeira página
        required_fields = ['firstname', 'lastname', 'username', 'email', 'password', 'day', 'month', 'year']
        if not all(request.form.get(field) for field in required_fields):
            flash('Preencha todos os campos obrigatórios', 'erro')
            return redirect('/cadastro')

        # Store first name and last name separately
        session['cadastro_dados'] = {
            'nome': request.form['firstname'],
            'sobrenome': request.form['lastname'],
            'usuario': request.form['username'],
            'email': request.form['email'],
            'senha': generate_password_hash(request.form['password']),
            'data_nascimento': f"{request.form['day']}/{request.form['month']}/{request.form['year']}"
        }
        
        return redirect('/cadastro2')
    except Exception as e:
        print(f"Erro ao processar primeira etapa: {e}")
        flash('Erro ao processar dados do cadastro', 'erro')
        return redirect('/cadastro')

@sistema.route("/finalizar_cadastro", methods=["POST"])
def finalizar_cadastro():
    if 'cadastro_dados' not in session:
        flash('Por favor, complete a primeira etapa do cadastro', 'erro')
        return redirect('/cadastro')

    try:
        dados = session['cadastro_dados']
        
        # Get form data
        telefone = request.form.get('phone', '')
        curso = request.form.get('curso', '')
        polo = request.form.get('polo', '')
        foto = request.files["foto"] 

        # Updated validation (removed turma check)
        if not curso or not telefone or not polo:
            flash('Preencha os campos obrigatórios: telefone e curso', 'erro')
            return redirect('/cadastro2')

        conecta = conecta_db()
        if not conecta:
            flash('Erro ao conectar ao banco de dados', 'erro')
            return redirect('/cadastro2')

        try:
            with conecta.cursor() as cursor:
                # First, ensure the table exists with the correct structure
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS aluno (
                        aluno_id SERIAL PRIMARY KEY,
                        nome VARCHAR(100) NOT NULL,
                        sobrenome VARCHAR(100) NOT NULL,
                        usuario VARCHAR(100) UNIQUE NOT NULL,
                        data_nascimento DATE NOT NULL,
                        email VARCHAR(100) UNIQUE NOT NULL,
                        senha VARCHAR(255) NOT NULL,
                        telefone VARCHAR(20) NOT NULL,
                        curso VARCHAR(100) NOT NULL,
                        foto BYTEA
                    )
                """)
                conecta.commit()

                # Convert date to correct format
                data_partes = dados['data_nascimento'].split('/')
                data_formatada = f"{data_partes[2]}-{data_partes[1]}-{data_partes[0]}"
                
                

                # Insert new user
                cursor.execute("""
                    INSERT INTO aluno 
                    (nome, sobrenome, usuario, data_nascimento, email, senha, telefone, curso, polo, foto) 
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING aluno_id, usuario
                """, (
                    dados['nome'],
                    dados['sobrenome'],
                    dados['usuario'],
                    data_formatada,
                    dados['email'],
                    dados['senha'],
                    telefone,
                    curso,
                    polo,
                    foto.read()  # Converte para formato binário
                ))
                
                novo_usuario = cursor.fetchone()
                conecta.commit()

                # Configure user session
                session.pop('cadastro_dados', None)
                session.permanent = True
                session['logged_in'] = True
                session['nome'] = dados['nome']      # nome
                session['curso'] = curso 
                session['polo']  = polo          # curso
                session['user_id'] = novo_usuario[0] # id do usuário

                flash('Cadastro realizado com sucesso!', 'sucesso')
                return redirect(url_for('homepage'))

        except Exception as e:
            print(f"Erro detalhado no banco de dados: {e}")
            flash(f'Erro ao salvar os dados: {str(e)}', 'erro')
            conecta.rollback()  # Added rollback on error
            return redirect('/cadastro2')
        finally:
            conecta.close()

    except Exception as e:
        print(f"Erro ao finalizar cadastro: {e}")
        flash(f'Erro ao processar o cadastro: {str(e)}', 'erro')
        return redirect('/cadastro2')


#carregar o perfil com as postagens incluso
@sistema.route("/perfil/<int:user_id>")
@login_required
def perfil(user_id):
    conexao = conecta_db()
    if not conexao:
        return "Erro ao conectar ao banco de dados.", 500
    
    try:
        
        # Buscar informações do usuário na tabela 'aluno'
        with conexao.cursor() as cursor:
            cursor.execute("""
                SELECT aluno_id, nome, sobrenome, curso, foto
                FROM aluno 
                WHERE aluno_id = %s
            """, (user_id,))
            user_info = cursor.fetchone()

        if not user_info:
            return "Usuário não encontrado", 404

        # Buscar as postagens do usuário na tabela 'postagens'
        with conexao.cursor() as cursor:
            cursor.execute("""
                SELECT 
                    postagens.postagens, 
                    postagens.postagens_id, 
                    postagens.data, 
                    postagens.hora, 
                    aluno.nome,
                    aluno.foto AS foto_perfil,  
                    postagens.foto AS foto_postagem,  
                    (SELECT COUNT(*) FROM curtidas WHERE curtidas.postagens_id = postagens.postagens_id) AS numero_curtidas,
                    (SELECT COUNT(*) FROM comentarios WHERE comentarios.postagens_id = postagens.postagens_id) AS numero_comentarios,
                    (SELECT ARRAY_AGG(json_build_array(comentarios.comentario, aluno.nome))
                     FROM comentarios
                     JOIN aluno ON comentarios.aluno_id = aluno.aluno_id
                     WHERE comentarios.postagens_id = postagens.postagens_id) AS comentarios_com_nomes
                FROM postagens
                JOIN aluno ON postagens.aluno_id = aluno.aluno_id
                WHERE postagens.aluno_id = %s
                ORDER BY postagens.data DESC, postagens.hora DESC
            """, (user_id,))
            user_posts = cursor.fetchall()

        return render_template("perfil.html", user=user_info, posts=user_posts)

    except Exception as e:
        print(f"Erro ao carregar perfil: {e}")
        return "Erro ao carregar perfil", 500

    finally:
        conexao.close()



#atualizar a foto de perfil
@sistema.route("/alterar_foto", methods=["POST"])
@login_required
def alterar_foto():
    if "foto" not in request.files:
        return jsonify({"success": False, "message": "Nenhuma foto enviada!"})

    foto = request.files["foto"]
    
    if foto.filename == "":
        return jsonify({"success": False, "message": "Arquivo inválido!"})

    try:
        # Salvar a imagem no banco de dados
        conexao = conecta_db()
        if not conexao:
            return jsonify({"success": False, "message": "Erro ao conectar ao banco de dados!"})

        with conexao.cursor() as cursor:
            cursor.execute("""
                UPDATE aluno SET foto = %s WHERE aluno_id = %s
            """, (foto.read(), session['user_id']))
            conexao.commit()

        # Recuperar a nova foto para atualizar na interface
        with conexao.cursor() as cursor:
            cursor.execute("SELECT foto FROM aluno WHERE aluno_id = %s", (session['user_id'],))
            nova_foto = cursor.fetchone()
        
        conexao.close()

        # Converter para base64 e enviar ao front-end
        nova_foto_base64 = base64.b64encode(nova_foto[0]).decode("utf-8")
        return jsonify({"success": True, "nova_foto": nova_foto_base64})

    except Exception as e:
        print(f"Erro ao atualizar foto: {e}")
        return jsonify({"success": False, "message": "Erro ao processar imagem!"})



#excluir postagem do perfil
@sistema.route("/excluir_postagem/<int:postagens_id>", methods=["GET", "POST"])
@login_required
def excluir_postagem(postagens_id):
    conexao = conecta_db()
    if not conexao:
        return "Erro ao conectar ao banco de dados.", 500

    try:
        with conexao.cursor() as cursor:
            cursor.execute("DELETE FROM postagens WHERE postagens_id = %s AND aluno_id = %s", (postagens_id, session.get("user_id")))
            conexao.commit()

        return redirect(url_for("perfil", user_id=session.get("user_id")))

    except Exception as e:
        print(f"Erro ao excluir postagem: {e}")
        return "Erro ao excluir postagem", 500

    finally:
        conexao.close()


@sistema.route("/publicacao_eventos", methods=["POST"])
def criar_evento():
    conexao = conecta_db()
    if not conexao:
        return "Erro ao conectar ao banco de dados", 500

    try:
        aluno_id = session['user_id']
        nome = request.form.get("nome")
        descricao = request.form.get("descricao")
        custo1 = request.form.get("custo")
        custo = float(custo1)
        data = request.form.get("data")
        horario = request.form.get("horario")

        with conexao.cursor() as cursor:
            sql = """INSERT INTO evento (nome, informacao, custo, data_evento, horario, aluno_id) 
                     VALUES (%s, %s, %s, %s, %s, %s)"""
            cursor.execute(sql, (nome, descricao, custo, data, horario, aluno_id))
            conexao.commit()

        return "Evento criado com sucesso!", 200

    except Exception as e:
        print(f"Erro ao inserir evento: {e}")
        return "Erro ao criar evento", 500

    finally:
        conexao.close()

#rota do home em questão de comentar e curtir
@sistema.route("/curtir/<int:postagens_id>", methods=["POST"])
@login_required
def curtindo(postagens_id):
    conexao = conecta_db()
    if not conexao:
        return jsonify({"error": "Erro ao conectar ao banco de dados."}), 500

    user_id = session.get("user_id")  # Obtém o ID do usuário logado

    try:
        with conexao.cursor() as cursor:
            # Verifica se o usuário já curtiu esta postagem
            cursor.execute("SELECT 1 FROM curtidas WHERE aluno_id = %s AND postagens_id = %s", (user_id, postagens_id))
            curtida_existente = cursor.fetchone()

            # Busca a quantidade de curtidas independentemente da condição
            cursor.execute("SELECT COUNT(*) FROM curtidas WHERE postagens_id = %s", (postagens_id,))
            total_curtidas = cursor.fetchone()[0]

            if curtida_existente:
                return jsonify({"message": "Já curtiu esta postagem.", "total_curtidas": total_curtidas})  # Retorna o número de curtidas

            # Registra a curtida
            cursor.execute("INSERT INTO curtidas (aluno_id, postagens_id) VALUES (%s, %s)", (user_id, postagens_id))
            conexao.commit()

        return jsonify({"message": "Postagem curtida com sucesso!", "total_curtidas": total_curtidas})
    except Exception as e:
        print(f"Erro ao curtir postagem: {e}")
        return jsonify({"error": "Erro ao curtir postagem."}), 500
    finally:
        if conexao:
            conexao.close()



@sistema.route("/comentar/<int:postagens_id>", methods=["POST"])
@login_required
def comentando(postagens_id):
    conexao = conecta_db()
    if not conexao:
        return "Erro ao conectar ao banco de dados.", 500

    comentario = request.form.get("comentario")  # Captura o comentário do formulário
    usuario_id = session.get("user_id")  # Obtém o ID do usuário logado

    if not comentario.strip():  # Verifica se o comentário não está vazio
        return "Comentário inválido!", 400

    try:
        with conexao.cursor() as cursor:
            cursor.execute("""
                INSERT INTO comentarios (postagens_id, aluno_id, comentario, data_hora)
                VALUES (%s, %s, %s, NOW())
            """, (postagens_id, usuario_id, comentario))
            conexao.commit()

        return redirect(url_for("homepage"))  # Redireciona para a homepage
    except Exception as e:
        print(f"Erro ao comentar: {e}")
        return "Erro ao comentar", 500
    finally:
        conexao.close()


@sistema.route("/compartilhar/<int:postagens_id>", methods=["POST"])
@login_required
def compartilhar(postagens_id):
    conexao = conecta_db()
    if not conexao:
        return "Erro ao conectar ao banco de dados", 500

    try:
        aluno_id = session.get("user_id")  # ID do aluno logado (compartilhador)
        if not aluno_id:
            return "Usuário não autenticado", 401

        with conexao.cursor() as cursor:
            # Buscar dados da postagem original
            cursor.execute("""
                SELECT postagens, foto
                FROM postagens
                WHERE postagens_id = %s
            """, (postagens_id,))
            postagem_original = cursor.fetchone()

            if not postagem_original:
                return "Postagem original não encontrada", 404

            # Criar nova postagem com os mesmos dados
            cursor.execute("""
                INSERT INTO postagens (postagens, foto, aluno_id, data, hora)
                VALUES (%s, %s, %s, CURRENT_DATE, CURRENT_TIME)
            """, (postagem_original[0], postagem_original[1], aluno_id))

            conexao.commit()

        return redirect(url_for("homepage"))  # Redirecionar para a página inicial
    except Exception as e:
        print(f"Erro ao compartilhar postagem: {e}")
        return "Erro ao compartilhar postagem", 500
    finally:
        conexao.close()



#rota para postar

@sistema.route("/postar_foto", methods=["POST"])
@login_required
def postando_foto():
    try:
        if "foto" not in request.files:
            return "Nenhum arquivo foi enviado", 400

        foto = request.files["foto"]  # Captura o arquivo enviado

        if foto.filename == "":
            return "Nenhum arquivo selecionado", 400

        postagens_texto = request.form.get("postagens")  # Captura o texto da postagem
        if not postagens_texto or postagens_texto.strip() == "":
            return "O campo texto da postagem é obrigatório", 400

        aluno_id = session.get("user_id")  # ID do usuário logado

        # Inicializar a conexão com o banco de dados
        conexao = conecta_db()
        if not conexao:
            return "Erro ao conectar ao banco de dados", 500

        try:
            with conexao.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO postagens (postagens, foto, aluno_id, data, hora) 
                    VALUES (%s, %s, %s, CURRENT_DATE, CURRENT_TIME)
                    """,
                    (postagens_texto, foto.read(), aluno_id)
                )
                conexao.commit()
        except Exception as e:
            print("Erro ao salvar a foto:", str(e))
            return "Erro ao salvar a foto", 500
        finally:
            # Garantir que a conexão seja fechada
            conexao.close()

        return redirect(url_for("homepage"))
    except Exception as e:
        print("Erro geral:", str(e))
        return "Erro inesperado no servidor", 500



# Rota para processar os dados enviados pelo formulário
@sistema.route("/processar_dados", methods=["POST"])
def processar_dados():
        conteudo = request.form.get("conteudo")  # Recebe o conteúdo enviado no formulário
        aluno_id = session.get("user_id")  # Obtém o ID do aluno da sessão
        data_hora_atual = datetime.now()

        conexao = conecta_db()
        cursor = conexao.cursor()
        

        cursor.execute(
                "INSERT INTO postagens (postagens, data, hora, aluno_id) VALUES (%s, %s, %s, %s)",
                (conteudo, data_hora_atual.date(), data_hora_atual.time(), aluno_id)
        )
        conexao.commit()
        cursor.close()
        conexao.close()
        return redirect(url_for("homepage"))

        

#@sistema.route("/publicacao_texto", methods=['POST'])
#@login_required
#def publicacao_texto():
    #try:
        # Obtém os dados do formulário enviado
        texto = request.form.get('conteudo')

        # Valida se o texto não está vazio
        if not texto or not texto.strip():
            return render_template('erro.html', mensagem='Texto não pode estar vazio ou apenas com espaços.')

        # Valida o tamanho do texto (por exemplo, até 500 caracteres)
        if len(texto) > 500:
            return render_template('erro.html', mensagem='Texto excede o limite permitido de caracteres.')

        # Salva os dados no banco de dados
        conexao = conecta_db()
        if not conexao:
            return render_template('erro.html', mensagem='Erro ao conectar ao banco de dados.')

        
        with conexao.cursor() as cursor:
            cursor.execute("INSERT INTO postagens (texto) VALUES (%s)", (texto,))
            conexao.commit()
            conexao.close()
        # Redireciona para uma página de sucesso
        return render_template('home.html', mensagem='Postagem salva com sucesso!')
    #except Exception as e:
        print(f"Erro inesperado: {e}")
        return render_template('erro.html', mensagem='Erro inesperado no servidor.')

#rota para filtrar os usuarios que estão no

@sistema.route('/pesquisanado', methods=['GET'])
@login_required
def pesquisando():
    query = request.args.get('query')  # Captura o texto digitado no frontend

    conecta = conecta_db()
    cursor = conecta.cursor()

    # Consulta para buscar nome e foto
    cursor.execute("SELECT aluno_id, nome, foto FROM aluno WHERE nome LIKE %s", (f"%{query}%",))
    resultados = cursor.fetchall()

    conecta.close()

    # Retorna os resultados com ID, nome e foto como base64
    return jsonify([{
        'id': resultado[0],
        'nome': resultado[1],
        'foto': base64.b64encode(resultado[2]).decode('utf-8') if resultado[2] else None
    } for resultado in resultados])
    

@sistema.route('/buscar_usuario', methods=['GET'])
@login_required
def buscar():
    usuario_parametro = request.args.get('nome')

    conexao = conecta_db()
    cursor = conexao.cursor()

    try:
        if usuario_parametro.isdigit():  # Se for um número, busca pelo ID
            cursor.execute("SELECT aluno_id FROM aluno WHERE aluno_id = %s", (usuario_parametro,))
        else:  # Se for um nome, busca pelo nome
            cursor.execute("SELECT aluno_id FROM aluno WHERE nome = %s", (usuario_parametro,))

        resultado = cursor.fetchone()
        conexao.close()

        if resultado:
            return jsonify({'id': resultado[0]})
        else:
            return jsonify({'error': 'Usuário não encontrado'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500



@sistema.route('/enviar_mensagem', methods=['POST'])
@login_required
def enviar():
    try:
        if 'user_id' not in session:
            return jsonify({'error': 'Usuário não autenticado'}), 401

        remetente_id = session.get("user_id")  # Obtém o ID do usuário logado automaticamente
        data = request.json
        destinatario_id = data.get('aluno_id_destinatario')
        conteudo = data.get('conteudo')

        if not destinatario_id or not conteudo:
            return jsonify({'error': 'Dados incompletos'}), 400

        conn = conecta_db()
        with conn.cursor() as cur:
            cur.execute("INSERT INTO mensagens (aluno_id_remetente, aluno_id_destinatario, conteudo) VALUES (%s, %s, %s);",
                        (remetente_id, destinatario_id, conteudo))
            conn.commit()
        conn.close()

        return jsonify({'message': 'Mensagem enviada com sucesso'}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@sistema.route('/mensagens/<int:destinatario_id>', methods=['GET'])
@login_required
def obter_mensagens(destinatario_id):
    try:
        conn = conecta_db()
        with conn.cursor() as cur:
            cur.execute("SELECT aluno_id_remetente, conteudo FROM mensagens WHERE aluno_id_destinatario = %s", (destinatario_id,))
            mensagens = cur.fetchall()
        conn.close()

        if mensagens:
            return jsonify([
                {'remetente_id': msg[0], 'conteudo': msg[1]} for msg in mensagens
            ]), 200
        else:
            return jsonify([]), 200  # Retorna uma lista vazia se não houver mensagens
    except Exception as e:
        return jsonify({'error': str(e)}), 500



if __name__ == "__main__":
    sistema.run(debug=True, port=8085, host='127.0.0.1')
