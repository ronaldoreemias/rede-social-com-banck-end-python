document.getElementById("publicacao_texto").addEventListener("submit", async function(event) {
    event.preventDefault();

    const conteudo = document.getElementById("conteudo").value;

    // Simples validação/sanitização contra scripts maliciosos
    if (/<script.*?>.*?<\/script>/gi.test(conteudo)) {
        alert("Conteúdo inválido! Scripts maliciosos não são permitidos.");
        return;
    }

    // Enviando dados sanitizados para o backend
    try {
        const response = await fetch("/processar_dados", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ conteudo })
        });

        if (response.ok) {
            alert("Publicado com sucesso!");
        } else {
            alert("Erro ao publicar.");
        }
    } catch (error) {
        console.error("Erro ao enviar os dados:", error);
    }
});


document.addEventListener("DOMContentLoaded", function () {
    // Seleciona todos os botões de curtir
    const botoesCurtir = document.querySelectorAll(".heart-btn");

    botoesCurtir.forEach(function (botao) {
        botao.addEventListener("click", async function (event) {
            event.preventDefault(); // Evita que a página seja recarregada

            const postagensId = this.dataset.postagensId; // Obtém o ID da postagem do botão
            const url = `/curtir/${postagensId}`; // Constrói a URL da rota

            try {
                const response = await fetch(url, { method: "POST" }); // Faz a requisição POST
                if (!response.ok) {
                    throw new Error("Erro ao processar a curtida");
                }

                const data = await response.json(); // Converte a resposta para JSON

                if (data.error) {
                    console.error(data.error); // Mostra o erro no console
                    return;
                }

                // Atualiza o número de curtidas na interface
                const contadorCurtidas = document.querySelector(`#curtidas-${postagensId}`);
                if (contadorCurtidas) {
                    contadorCurtidas.textContent = data.total_curtidas; // Atualiza o número de curtidas
                }

                console.log(data.message); // Mostra a mensagem de sucesso no console
            } catch (error) {
                console.error("Erro ao curtir postagem:", error);
            }
        });
    });
});

function exibirReel(id) {
    alert(`Exibindo reel com ID: ${id}`);
    // Aqui você pode abrir um modal ou redirecionar para outra página
}





