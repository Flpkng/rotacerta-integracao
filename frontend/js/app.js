
const API = "";

let entregas = [];
let paginaAtual = 1;
let totalPaginas = 1;
let graficoStatus = null;
let consultaEmAndamento = false;

const POR_PAGINA = 20;

const $ = id => document.getElementById(id);

function escapar(valor) {
    return String(valor ?? "").replace(/[&<>"']/g, caractere => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[caractere]);
}

function formatarData(valor) {
    if (!valor) return "Não informada";

    const data = new Date(valor);

    if (Number.isNaN(data.getTime())) return "Não informada";

    return data.toLocaleDateString("pt-BR");
}

function formatarNumero(valor) {
    return Number(valor || 0).toLocaleString("pt-BR");
}

function normalizar(texto) {
    return String(texto || "")
        .normalize("NFD")
        .replace(/[\u0300-\u036f]/g, "")
        .toLowerCase();
}

function classificarStatus(status) {
    const texto = normalizar(status);

    if (texto.includes("entregue")) return "delivered";

    if (
        texto.includes("ocorrencia") ||
        texto.includes("problema") ||
        texto.includes("atraso") ||
        texto.includes("devolucao")
    ) return "problem";

    if (
        texto.includes("transito") ||
        texto.includes("rota") ||
        texto.includes("transferencia")
    ) return "transit";

    return "";
}

function criarBadge(status) {
    const classe = classificarStatus(status);

    return `
        <span class="status-badge ${classe}">
            ${escapar(status || "Não informado")}
        </span>
    `;
}

async function requisitar(url) {
    const resposta = await fetch(API + url);

    if (!resposta.ok) {
        let mensagem = `Erro HTTP ${resposta.status}`;

        try {
            const dados = await resposta.json();
            mensagem = dados.detail || mensagem;
        } catch {}

        throw new Error(mensagem);
    }

    return resposta.json();
}


// ==========================================
// NAVEGAÇÃO
// ==========================================

function abrirPagina(nome) {
    document.querySelectorAll(".page").forEach(pagina => {
        pagina.classList.remove("active");
    });

    document.querySelectorAll(".nav-item").forEach(botao => {
        botao.classList.toggle(
            "active",
            botao.dataset.page === nome
        );
    });

    const pagina = $(nome);

    if (!pagina) return;

    pagina.classList.add("active");

    const titulos = {
        dashboard: "Visão geral",
        entregas: "Entregas",
        rastreamento: "Rastreamento",
        ocorrencias: "Ocorrências",
        sincronizacao: "Sincronização",
        configuracoes: "Configurações"
    };

    $("page-title").textContent = titulos[nome] || nome;

    if (nome === "entregas") {
        carregarPaginaEntregas();
    }

    if (nome === "sincronizacao") {
        verificarAPI();
    }
}

document.querySelectorAll("[data-page]").forEach(botao => {
    botao.addEventListener("click", () => {
        abrirPagina(botao.dataset.page);
    });
});


// ==========================================
// CARREGAMENTO DO DASHBOARD
// ==========================================

async function carregarDashboard() {
    if (consultaEmAndamento) return;

    consultaEmAndamento = true;

    try {
        const dados = await requisitar(
            "/entregas?pagina=1&por_pagina=100"
        );

        entregas = dados.entregas || [];

        $("total-entregas").textContent =
            formatarNumero(dados.total);

        $("sync-total").textContent =
            formatarNumero(dados.total);

        $("last-panel-update").textContent =
            new Date().toLocaleString("pt-BR");

        $("sync-result").textContent = "Consulta concluída";

        const entregues = entregas.filter(
            item => classificarStatus(item.status) === "delivered"
        ).length;

        const ocorrencias = entregas.filter(
            item => classificarStatus(item.status) === "problem"
        ).length;

        const andamento = entregas.filter(
            item => classificarStatus(item.status) === "transit"
        ).length;

        $("total-entregues").textContent = formatarNumero(entregues);
        $("total-andamento").textContent = formatarNumero(andamento);
        $("total-ocorrencias").textContent = formatarNumero(ocorrencias);

        renderizarResumo(entregues, andamento, ocorrencias);
        renderizarGrafico();
        renderizarTabelaDashboard();

        $("api-status").textContent = "Conectada";

        atualizarHorario();

    } catch (erro) {
        console.error("Erro ao carregar dashboard:", erro);

        $("api-status").textContent = "Indisponível";
        $("sync-result").textContent = "Falha na consulta";

        mostrarErroTabela(
            "dashboard-table",
            6,
            "Não foi possível carregar os dados da API."
        );

    } finally {
        consultaEmAndamento = false;
    }
}

function atualizarHorario() {
    const horario = new Date().toLocaleTimeString("pt-BR", {
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit"
    });

    $("last-panel-update").textContent = horario;

    $("footer-date").textContent =
        new Date().toLocaleDateString("pt-BR");
}


// ==========================================
// GRÁFICO
// ==========================================

function renderizarGrafico() {
    const elemento = $("status-chart");

    if (!elemento || typeof Chart === "undefined") {
        return;
    }

    const contagem = {};

    entregas.forEach(entrega => {
        const status = entrega.status || "Não informado";

        contagem[status] = (contagem[status] || 0) + 1;
    });

    const labels = Object.keys(contagem);
    const valores = Object.values(contagem);

    if (graficoStatus) {
        graficoStatus.destroy();
    }

    graficoStatus = new Chart(elemento, {
        type: "doughnut",

        data: {
            labels,
            datasets: [{
                data: valores,
                backgroundColor: [
                    "#438cff",
                    "#20c997",
                    "#a78bfa",
                    "#f4a340",
                    "#f87171",
                    "#64748b",
                    "#38bdf8"
                ],
                borderColor: "#111d31",
                borderWidth: 3,
                hoverOffset: 7
            }]
        },

        options: {
            responsive: true,
            maintainAspectRatio: false,
            cutout: "68%",

            plugins: {
                legend: {
                    position: "bottom",
                    labels: {
                        color: "#a7b6cb",
                        padding: 13,
                        font: {
                            size: 10
                        }
                    }
                }
            }
        }
    });
}


// ==========================================
// RESUMO DOS STATUS
// ==========================================

function renderizarResumo(entregues, andamento, ocorrencias) {
    const total = entregas.length || 1;

    const itens = [
        {
            nome: "Entregues",
            quantidade: entregues,
            cor: "#20c997"
        },
        {
            nome: "Em andamento",
            quantidade: andamento,
            cor: "#438cff"
        },
        {
            nome: "Com ocorrência",
            quantidade: ocorrencias,
            cor: "#f4a340"
        }
    ];

    $("status-summary").innerHTML = itens.map(item => {
        const percentual = (item.quantidade / total) * 100;

        return `
            <div>
                <div class="summary-item">
                    <span>${item.nome}</span>
                    <strong>${item.quantidade}</strong>
                </div>

                <div class="summary-track">
                    <div class="summary-fill"
                        style="
                            width:${percentual}%;
                            background:${item.cor};
                        ">
                    </div>
                </div>
            </div>
        `;
    }).join("") + `
        <p style="color:#71839e;font-size:10px;">
            Indicadores calculados sobre as 100 entregas mais recentes.
        </p>
    `;
}


// ==========================================
// TABELA DO DASHBOARD
// ==========================================

function renderizarTabelaDashboard() {
    const recentes = entregas.slice(0, 8);

    if (!recentes.length) {
        mostrarErroTabela(
            "dashboard-table",
            6,
            "Nenhuma entrega encontrada."
        );
        return;
    }

    $("dashboard-table").innerHTML = recentes.map(entrega => `
        <tr>
            <td class="delivery-code">
                ${escapar(entrega.codigo_rastreio)}
            </td>

            <td>${escapar(entrega.destinatario_nome || "Não informado")}</td>

            <td>
                ${escapar(entrega.destinatario_cidade || "-")}
                / ${escapar(entrega.destinatario_uf || "-")}
            </td>

            <td>${criarBadge(entrega.status)}</td>

            <td>${formatarData(entrega.previsao_entrega)}</td>

            <td>
                <button class="action-button"
                    data-detail="${escapar(entrega.codigo_rastreio)}">
                    Detalhes →
                </button>
            </td>
        </tr>
    `).join("");
}


// ==========================================
// LISTAGEM E PAGINAÇÃO
// ==========================================

async function carregarPaginaEntregas() {
    const status = $("status-filter").value;

    try {
        const parametroStatus = status
            ? `&status=${encodeURIComponent(status)}`
            : "";

        const dados = await requisitar(
            `/entregas?pagina=${paginaAtual}&por_pagina=${POR_PAGINA}${parametroStatus}`
        );

        totalPaginas = Math.max(1, dados.total_paginas || 1);

        const lista = dados.entregas || [];

        renderizarTabelaEntregas(lista);

        $("pagination-info").textContent =
            `Página ${paginaAtual} de ${totalPaginas} · ${formatarNumero(dados.total)} registros`;

        $("previous-page").disabled = paginaAtual <= 1;
        $("next-page").disabled = paginaAtual >= totalPaginas;

        atualizarFiltroStatus();

    } catch (erro) {
        console.error(erro);

        mostrarErroTabela(
            "deliveries-table",
            6,
            "Não foi possível carregar as entregas."
        );
    }
}

function renderizarTabelaEntregas(lista) {
    const pesquisa = normalizar($("delivery-search").value);

    const filtradas = lista.filter(entrega => {
        const codigo = normalizar(entrega.codigo_rastreio);
        const destinatario = normalizar(entrega.destinatario_nome);

        return codigo.includes(pesquisa) ||
            destinatario.includes(pesquisa);
    });

    if (!filtradas.length) {
        mostrarErroTabela(
            "deliveries-table",
            6,
            "Nenhuma entrega encontrada nesta página."
        );
        return;
    }

    $("deliveries-table").innerHTML = filtradas.map(entrega => `
        <tr>
            <td class="delivery-code">
                ${escapar(entrega.codigo_rastreio)}
            </td>

            <td>${escapar(entrega.destinatario_nome || "Não informado")}</td>

            <td>
                ${escapar(entrega.destinatario_cidade || "-")}
                / ${escapar(entrega.destinatario_uf || "-")}
            </td>

            <td>${criarBadge(entrega.status)}</td>

            <td>${formatarData(entrega.previsao_entrega)}</td>

            <td>
                <button class="action-button"
                    data-detail="${escapar(entrega.codigo_rastreio)}">
                    Ver detalhes →
                </button>
            </td>
        </tr>
    `).join("");
}

function atualizarFiltroStatus() {
    const select = $("status-filter");

    if (select.dataset.loaded) return;

    const statusUnicos = [
        ...new Set(
            entregas
                .map(item => item.status)
                .filter(Boolean)
        )
    ].sort();

    statusUnicos.forEach(status => {
        const option = document.createElement("option");
        option.value = status;
        option.textContent = status;
        select.appendChild(option);
    });

    select.dataset.loaded = "true";
}

$("previous-page").addEventListener("click", () => {
    if (paginaAtual > 1) {
        paginaAtual--;
        carregarPaginaEntregas();
    }
});

$("go-to-page").addEventListener("click", () => {
    const numero = Number($("page-number").value);

    if (
        !Number.isInteger(numero) ||
        numero < 1 ||
        numero > totalPaginas
    ) {
        alert(`Digite uma página entre 1 e ${totalPaginas}.`);
        return;
    }

    paginaAtual = numero;
    carregarPaginaEntregas();

    $("page-number").value = "";
});

$("page-number").addEventListener("keydown", evento => {
    if (evento.key === "Enter") {
        $("go-to-page").click();
    }
});

$("next-page").addEventListener("click", () => {
    if (paginaAtual < totalPaginas) {
        paginaAtual++;
        carregarPaginaEntregas();
    }
});

$("status-filter").addEventListener("change", () => {
    paginaAtual = 1;
    carregarPaginaEntregas();
});

$("delivery-search").addEventListener("input", () => {
    carregarPaginaEntregas();
});

$("clear-filters").addEventListener("click", () => {
    $("delivery-search").value = "";
    $("status-filter").value = "";
    paginaAtual = 1;
    carregarPaginaEntregas();
});


// ==========================================
// DETALHES DA ENTREGA
// ==========================================

async function abrirDetalhes(codigo) {
    $("delivery-modal").classList.add("open");

    $("delivery-details").innerHTML =
        '<p class="empty-message">Carregando informações...</p>';

    try {
        const entrega = await requisitar(
            `/entregas/${encodeURIComponent(codigo)}`
        );

        const campos = [
            ["Código de rastreio", entrega.codigo_rastreio],
            ["Nota fiscal", entrega.nota_fiscal],
            ["Pedido do cliente", entrega.pedido_cliente],
            ["Destinatário", entrega.destinatario_nome],
            ["Cidade de destino", entrega.destinatario_cidade],
            ["UF de destino", entrega.destinatario_uf],
            ["Cidade de origem", entrega.origem_cidade],
            ["UF de origem", entrega.origem_uf],
            ["Peso", entrega.peso_kg],
            ["Volumes", entrega.volumes],
            ["Valor da mercadoria", entrega.valor_mercadoria],
            ["Valor do frete", entrega.valor_frete],
            ["Status", entrega.status],
            ["Previsão de entrega", formatarData(entrega.previsao_entrega)],
            ["Data de entrega", formatarData(entrega.entregue_em)]
        ];

        $("delivery-details").innerHTML = `
            <div class="detail-grid">
                ${campos.map(([nome, valor]) => `
                    <div class="detail-field">
                        <span>${escapar(nome)}</span>
                        <strong>${escapar(valor || "Não informado")}</strong>
                    </div>
                `).join("")}
            </div>

            <div style="margin-top:22px;">
                <button class="secondary-button"
                    data-occurrence="${escapar(codigo)}">
                    Consultar ocorrências →
                </button>
            </div>
        `;

    } catch (erro) {
        $("delivery-details").innerHTML = `
            <p class="empty-message">
                Não foi possível consultar os detalhes: ${escapar(erro.message)}
            </p>
        `;
    }
}

document.addEventListener("click", evento => {
    const detalhe = evento.target.closest("[data-detail]");

    if (detalhe) {
        abrirDetalhes(detalhe.dataset.detail);
        return;
    }

    const ocorrencia = evento.target.closest("[data-occurrence]");

    if (ocorrencia) {
        const codigo = ocorrencia.dataset.occurrence;

        $("delivery-modal").classList.remove("open");
        $("occurrence-code").value = codigo;

        abrirPagina("ocorrencias");
        consultarOcorrencias();
    }
});

$("close-modal").addEventListener("click", () => {
    $("delivery-modal").classList.remove("open");
});

$("delivery-modal").addEventListener("click", evento => {
    if (evento.target === $("delivery-modal")) {
        $("delivery-modal").classList.remove("open");
    }
});


// ==========================================
// RASTREAMENTO
// ==========================================

async function consultarRastreamento() {
    const codigo = $("tracking-code").value.trim();

    if (!codigo) {
        $("tracking-result").innerHTML =
            '<p class="empty-message">Digite um código de rastreio.</p>';
        return;
    }

    $("tracking-result").innerHTML =
        '<p class="empty-message">Consultando entrega...</p>';

    try {
        const entrega = await requisitar(
            `/entregas/${encodeURIComponent(codigo)}`
        );

        $("tracking-result").innerHTML = `
            <div class="result-card">
                <h3>Entrega localizada</h3>

                <div class="detail-grid">
                    <div class="detail-field">
                        <span>Código</span>
                        <strong>${escapar(entrega.codigo_rastreio)}</strong>
                    </div>

                    <div class="detail-field">
                        <span>Status</span>
                        <strong>${escapar(entrega.status || "Não informado")}</strong>
                    </div>

                    <div class="detail-field">
                        <span>Destinatário</span>
                        <strong>${escapar(entrega.destinatario_nome || "-")}</strong>
                    </div>

                    <div class="detail-field">
                        <span>Destino</span>
                        <strong>
                            ${escapar(entrega.destinatario_cidade || "-")}
                            / ${escapar(entrega.destinatario_uf || "-")}
                        </strong>
                    </div>

                    <div class="detail-field">
                        <span>Previsão de entrega</span>
                        <strong>${formatarData(entrega.previsao_entrega)}</strong>
                    </div>
                </div>

                <div style="margin-top:20px;">
                    <button class="secondary-button"
                        data-occurrence="${escapar(codigo)}">
                        Consultar histórico de ocorrências →
                    </button>
                </div>
            </div>
        `;

    } catch (erro) {
        $("tracking-result").innerHTML = `
            <p class="empty-message">
                ${escapar(erro.message)}
            </p>
        `;
    }
}

$("tracking-button").addEventListener(
    "click",
    consultarRastreamento
);

$("tracking-code").addEventListener("keydown", evento => {
    if (evento.key === "Enter") consultarRastreamento();
});


// ==========================================
// OCORRÊNCIAS
// ==========================================

async function consultarOcorrencias() {
    const codigo = $("occurrence-code").value.trim();

    if (!codigo) {
        $("occurrence-result").innerHTML =
            '<p class="empty-message">Informe o código de rastreio.</p>';
        return;
    }

    $("occurrence-result").innerHTML =
        '<p class="empty-message">Consultando histórico...</p>';

    try {
        const ocorrencias = await requisitar(
            `/entregas/${encodeURIComponent(codigo)}/ocorrencias`
        );

        const lista = Array.isArray(ocorrencias)
            ? ocorrencias
            : [];

        lista.sort((a, b) =>
            new Date(b.ocorrido_em || 0) -
            new Date(a.ocorrido_em || 0)
        );

        $("occurrence-result").innerHTML = `
            <div class="result-card">
                <h3>Histórico de movimentações</h3>

                <div class="timeline">
                    ${lista.map(item => `
                        <div class="timeline-item">
                            <strong>${escapar(item.tipo || "Movimentação")}</strong>

                            <p>${escapar(item.descricao || "Sem descrição")}</p>

                            <p>Local: ${escapar(item.local || "Não informado")}</p>

                            <small>${formatarDataHora(item.ocorrido_em)}</small>
                        </div>
                    `).join("")}
                </div>
            </div>
        `;

    } catch (erro) {
        $("occurrence-result").innerHTML = `
            <p class="empty-message">
                ${escapar(erro.message)}
            </p>
        `;
    }
}

function formatarDataHora(valor) {
    if (!valor) return "Data não informada";

    const data = new Date(valor);

    if (Number.isNaN(data.getTime())) {
        return "Data não informada";
    }

    return data.toLocaleString("pt-BR");
}

$("occurrence-button").addEventListener(
    "click",
    consultarOcorrencias
);

$("occurrence-code").addEventListener("keydown", evento => {
    if (evento.key === "Enter") consultarOcorrencias();
});


// ==========================================
// SINCRONIZAÇÃO / CONEXÃO COM API
// ==========================================

async function verificarAPI() {
    try {
        await requisitar("/entregas?pagina=1&por_pagina=1");

        $("api-status").textContent = "Conectada";

    } catch (erro) {
        $("api-status").textContent = "Indisponível";
        console.error(erro);
    }
}

$("sync-refresh").addEventListener("click", async () => {
    await carregarDashboard();
    await verificarAPI();
});


// ==========================================
// ATUALIZAÇÃO DO PAINEL
// ==========================================

$("refresh-button").addEventListener(
    "click",
    carregarDashboard
);

$("dashboard-refresh").addEventListener(
    "click",
    carregarDashboard
);


// ==========================================
// INICIALIZAÇÃO
// ==========================================

document.addEventListener("DOMContentLoaded", () => {
    atualizarHorario();
    carregarDashboard();

    // Atualização automática a cada 60 segundos
    setInterval(() => {
        carregarDashboard();

        // Atualiza também a listagem caso esteja aberta
        if ($("entregas").classList.contains("active")) {
            carregarPaginaEntregas();
        }

    }, 60000);
});