@sistema.route("/finalizar_cadastro", methods=["POST"])
def finalizar_cadastro():
    if 'cadastro_dados' not in session:
        flash('Por favor, complete a primeira etapa do cadastro', 'erro')
        return redirect('/cadastro')

    try:
        dados = session['cadastro_dados']
        
        # Obter os dados do formulário e o arquivo da foto
        telefone = request.form.get('phone', '').strip()
        curso = request.form.get('curso', '').strip()
        polo = request.form.get('polo', '').strip()
        foto = request.files.get('foto')  # Alterado para lidar com arquivos

        # Validação dos dados
        if not curso or not telefone or not polo or not foto:
            flash('Preencha os campos obrigatórios, incluindo a foto.', 'erro')
            return redirect('/cadastro2')

        try:
            # Conectar ao banco
            conecta = conecta_db()
            if not conecta:
                flash('Erro ao conectar ao banco de dados', 'erro')
                return redirect('/cadastro2')

            with conecta.cursor() as cursor:
                # Garantir que a tabela existe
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
                        polo VARCHAR(100) NOT NULL,
                        foto BYTEA
                    )
                """)
                conecta.commit()

                # Formatando a data de nascimento
                data_partes = dados['data_nascimento'].split('/')
                data_formatada = f"{data_partes[2]}-{data_partes[1]}-{data_partes[0]}"
                
                # Ler o arquivo da foto como binário
                foto_binaria = foto.read()

                # Inserir os dados no banco de dados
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
                    psycopg2.Binary(foto_binaria)  # Converte para formato binário
                ))
                
                novo_usuario = cursor.fetchone()
                conecta.commit()

                # Configurar a sessão do usuário
                session.pop('cadastro_dados', None)
                session.permanent = True
                session['logged_in'] = True
                session['nome'] = dados['nome']
                session['user_id'] = novo_usuario[0]

                flash('Cadastro realizado com sucesso!', 'sucesso')
                return redirect(url_for('homepage'))

        except Exception as e:
            print(f"Erro detalhado no banco de dados: {e}")
            flash(f'Erro ao salvar os dados: {str(e)}', 'erro')
            conecta.rollback()
            return redirect('/cadastro2')
        finally:
            conecta.close()

    except Exception as e:
        print(f"Erro ao finalizar cadastro: {e}")
        flash(f'Erro ao processar o cadastro: {str(e)}', 'erro')
        return redirect('/cadastro2')
    



    <div class="postagem">
    {% if publicacoes %}
        {% for i in publicacoes %}
            <div class="post">
                <div class="header_postagem">
                    <!-- Exibir foto de perfil do autor -->
                    {% if i[5] %}
                        <img src="data:image/jpeg;base64,{{ i[5]|b64encode }}" alt="Foto de perfil" style="height: 40px;">
                    {% else %}
                        <img src="/static/img/profile/default.png" alt="Foto padrão">
                    {% endif %}
                    <p class="nome"><strong>{{ i[4] }}</strong></p> <!-- Nome do autor da postagem -->
                    <div>
                        <small>{{ i[2] }}</small> <!-- Data e hora -->
                    </div>
                </div>
                <div class="conteudo_da_postagem">
                    <div class="texto_postagem">
                        <p class="texto">{{ i[0] }}</p> 
                    </div><!-- Texto da postagem -->
                    
                    <!-- Exibir foto associada à postagem -->
                    {% if i[6] %}
                        <div class="area_foto_postagem">
                            <img class="foto_poste" src="data:image/jpeg;base64,{{ i[6]|b64encode }}" alt="Imagem da postagem" style="max-width: 300px; max-height: 300px;">
                        </div>
                    {% else %}
                        <!-- Caso não haja foto associada à postagem -->
                    {% endif %}
                </div>
            </div>
        {% endfor %}
    {% else %}
        <p>Nenhuma publicação encontrada.</p>
    {% endif %}
</div>
