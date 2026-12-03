document.addEventListener("DOMContentLoaded", function () {

    const cpf = document.getElementById("cpf");

    const telefone = document.getElementById("telefone");

    

    if (telefone) {

        telefone.addEventListener("input", function () {

            let valor = telefone.value.replace(/\D/g, "");

            valor = valor.replace(/^(\d{2})(\d)/g, "($1) $2");

            valor = valor.replace(/(\d{5})(\d)/, "$1-$2");

            telefone.value = valor;

        });

    }
    

    if (cpf) {

        cpf.addEventListener("input", function () {

            let valor = cpf.value.replace(/\D/g, "");

            valor = valor.substring(0, 11);

            valor = valor.replace(/(\d{3})(\d)/, "$1.$2");

            valor = valor.replace(/(\d{3})(\d)/, "$1.$2");

            valor = valor.replace(/(\d{3})(\d{1,2})$/, "$1-$2");

            cpf.value = valor;

        });

    }

    const modal = document.getElementById("meuModal");

    if (modal && !modal.open) {
        modal.showModal();
    }


    const btnFechar = document.getElementById("btnFechar");

    if (btnFechar && modal) {

        btnFechar.addEventListener("click", function () {
            modal.close();
        });

    }

});
