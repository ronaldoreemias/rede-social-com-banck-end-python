let usuarioDestinatario = null; // ID do destinatário

async function obterIdDestinatario(usuarioNome) {
    try {
        const response = await fetch(`/buscar_usuario?nome=${encodeURIComponent(usuarioNome)}`);
        if (!response.ok) {
            throw new Error("Erro ao buscar ID do destinatário.");
        }

        const resultado = await response.json();
        if (resultado && resultado.id) {
            usuarioDestinatario = resultado.id;
            console.log(`Destinatário atualizado: ${usuarioDestinatario}`);
        } else {
            alert("Usuário não encontrado.");
        }
    } catch (error) {
        console.error("Erro ao buscar destinatário:", error);
    }
}

async function abrirChat(usuarioId, usuarioNome) {
    usuarioDestinatario = usuarioId;

    const chatContainer = document.getElementById('chat-flutuante');
    const chatHeaderTitulo = document.getElementById('chat-header-titulo');
    const chatBox = document.getElementById('chat-box-sim');

    chatHeaderTitulo.innerText = `Chat com ${usuarioNome}`;
    chatContainer.style.display = 'block';

    chatBox.innerHTML = ''; // Limpa mensagens anteriores

    try {
        const response = await fetch(`/mensagens/${usuarioDestinatario}`);
        if (response.ok) {
            const mensagens = await response.json();
            const usuarioLogadoId = sessionStorage.getItem("user_id"); // Obtém ID do usuário logado

            mensagens.forEach(msg => {
                const mensagemElemento = document.createElement('div');
                
                if (msg.remetente_id == usuarioLogadoId) {
                    mensagemElemento.classList.add('mensagem-direita'); // Mensagem do usuário logado
                    mensagemElemento.textContent = `Você: ${msg.conteudo}`;
                } else {
                    mensagemElemento.classList.add('mensagem-esquerda'); // Mensagem do destinatário
                    mensagemElemento.textContent = msg.conteudo;
                }

                chatBox.appendChild(mensagemElemento);
            });
        } else {
            console.error("Erro ao carregar mensagens do servidor.");
            alert('Erro ao carregar mensagens.');
        }
    } catch (error) {
        console.error("Erro ao buscar mensagens:", error);
        alert('Erro ao buscar mensagens.');
    }
}





async function enviarMensagem() {
    const input = document.getElementById('mensagem-input');
    const mensagem = input.value.trim();

    if (!mensagem) {
        alert('Por favor, digite uma mensagem antes de enviar.');
        return;
    }

    if (!usuarioDestinatario) {
        alert('Erro: Usuário destinatário não definido.');
        return;
    }

    try {
        const response = await fetch('/enviar_mensagem', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                aluno_id_destinatario: usuarioDestinatario,
                conteudo: mensagem
            })
        });

        if (response.ok) {
            // Adiciona a mensagem ao chat imediatamente após o envio
            const chatBox = document.getElementById('chat-box-sim');
            const mensagemElemento = document.createElement('div');
            mensagemElemento.classList.add('mensagem-direita'); // Agora alinhando à direita
            mensagemElemento.textContent = `Você: ${mensagem}`;
            chatBox.appendChild(mensagemElemento);

            input.value = ''; // Limpa o campo de entrada
        } else {
            alert('Erro ao enviar mensagem. Tente novamente.');
        }
    } catch (error) {
        console.error("Erro ao enviar mensagem:", error);
        alert('Erro ao enviar mensagem.');
    }
}


function fecharChat() {
    document.getElementById('chat-flutuante').style.display = 'none';
    usuarioDestinatario = null;
}


function toggleChat() {
    const chatArea = document.querySelector('.area_chat');
    const userArea = document.querySelector('.area_usuarios_chat');
    
    // Alterna entre os estados inicial e deslizado
    chatArea.classList.toggle('deslizado');
    
    if (chatArea.classList.contains('deslizado')) {
        userArea.style.pointerEvents = 'none'; // Desabilita interação
    } else {
        userArea.style.pointerEvents = 'auto'; // Habilita interação
    }
}


