import os

from django.shortcuts import redirect, render
from .form import *
from .models import *
import requests
from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.db import transaction
import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from datetime import date, datetime, time
from django.utils import timezone




# views para a página inicial, login, logout, consultas e gestão de médicos

def home(request):
    return render(request, 'home.html')

def logout(request):
    auth_logout(request)
    return redirect("login")

def login(request):

    if request.method == "POST":

        identificador = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        User = get_user_model()

        # Verifica se o identificador é um e-mail
        usuarios = User.objects.filter(
            email__iexact=identificador
        )

        if usuarios.count() == 1:
            # Recupera o username associado ao e-mail
            username = usuarios.first().get_username()

        elif usuarios.count() > 1:
            # Evita autenticação ambígua com e-mails duplicados
            username = None

        else:
            # Caso não seja e-mail cadastrado, tenta como username
            username = identificador

        usuario = None

        if username:
            usuario = authenticate(
                request,
                username=username,
                password=password
            )

        if usuario is not None:

            auth_login(request, usuario)

            # Administrador
            if usuario.is_staff:
                return redirect("gestao")

            # Médico
            if hasattr(usuario, "medico"):
                return redirect("consultas")

            auth_logout(request)

            messages.error(
                request,
                "Sua conta não possui permissão de acesso."
            )

        else:
            messages.error(
                request,
                "Usuário, e-mail ou senha incorretos."
            )

    return render(request, "login.html")



@login_required(login_url="login")
def consultas(request):

    if not hasattr(request.user, "medico"):
        return redirect("login")

    medico = request.user.medico

    consultas_medico = Consulta.objects.filter(
        medico=medico
    ).select_related("paciente")

    return render(
        request,
        "consultas.html",
        {
            "consultas": consultas_medico
        }
    )


@login_required(login_url="login")
def gestao(request):
    if not request.user.is_staff:
        return redirect("login")

    medicos = Medico.objects.select_related(
        "especialidade",
        "usuario"
    ).all()

    especialidades = Especialidade.objects.all()

    return render(request, "gestao.html", {
        "medicos": medicos,
        "especialidades": especialidades
    })




@login_required(login_url="login")
def cadastrar_medico(request):
    if not request.user.is_staff:
        return redirect("login")

    if request.method != "POST":
        return redirect("gestao")

    User = get_user_model()

    nome = request.POST.get("nome", "").strip()
    crm = request.POST.get("crm", "").strip()
    especialidade_id = request.POST.get("especialidade")
    email = request.POST.get("email", "").strip().lower()
    senha = request.POST.get("senha", "")
    confirmar_senha = request.POST.get("confirmar_senha", "")


    if not all([nome, crm, especialidade_id, email, senha, confirmar_senha]):
        messages.error(request, "Preencha todos os campos.")
        return redirect("gestao")


    if senha != confirmar_senha:
        messages.error(request, "As senhas não coincidem.")
        return redirect("gestao")


    if len(senha) < 8:
        messages.error(request, "A senha deve possuir pelo menos 8 caracteres.")
        return redirect("gestao")


    if User.objects.filter(email__iexact=email).exists():
        messages.error(request, "Este e-mail já está cadastrado.")
        return redirect("gestao")

    if User.objects.filter(username__iexact=email).exists():
        messages.error(request, "Este nome de usuário já está cadastrado.")
        return redirect("gestao")

    if Medico.objects.filter(crm=crm).exists():
        messages.error(request, "Este CRM já está cadastrado.")
        return redirect("gestao")


    especialidade = Especialidade.objects.filter(
        id=especialidade_id
    ).first()

    if especialidade is None:
        messages.error(request, "Especialidade inválida.")
        return redirect("gestao")

    try:
        with transaction.atomic():

            usuario = User.objects.create_user(
                username=email,
                email=email,
                password=senha
            )

            Medico.objects.create(
                usuario=usuario,
                nome=nome,
                crm=crm,
                especialidade=especialidade
            )

        messages.success(
            request,
            f"Médico {nome} cadastrado com sucesso!"
        )

    except Exception:
        messages.error(
            request,
            "Não foi possível cadastrar o médico. Verifique os dados."
        )

    return redirect("gestao")

def listar_medico(request):

    medicos = Medico.objects.all()

    return render(
        request,
        "listar_medicos.html",
        {"medicos": medicos}
    )








# view para enviar mensagem de WhatsApp para o paciente com as opções de horários disponíveis


def enviar_whatsapp(numero, especialidade, data_consulta, horarios):

    opcoes = "\n".join(
        f"Opção {i} - Horário: {horario}"
        for i, horario in enumerate(horarios, start=1)
    )

    mensagem = f"""
Olá! 👋

Recebemos sua solicitação de atendimento.

🏥 Especialidade: {especialidade}
📅 Data: {data_consulta.strftime("%d/%m/%Y")}

Estes são os horários disponíveis:

{opcoes}

0 - Cancelar agendamento

Responda com o número do horário desejado ou digite 0 para cancelar.


"""

    print("\n========== ENVIO WHATSAPP ==========", flush=True)
    print(f"Telefone recebido: {numero}", flush=True)
    print(f"Especialidade: {especialidade}", flush=True)
    print(f"Data: {data_consulta}", flush=True)
    print(f"Horários: {horarios}", flush=True)

    try:
        response = requests.post(
            "http://evolution_api:8080/message/sendText/healthone",
            headers = {
                "apikey": os.getenv("EVOLUTION_API_KEY"),
                "Content-Type": "application/json"
            },
            json={
                "number": numero,
                "text": mensagem
            },
            timeout=15
        )

        print(f"Status HTTP: {response.status_code}", flush=True)
        print(f"Resposta Evolution: {response.text}", flush=True)

        response.raise_for_status()

        print("Requisição aceita pela Evolution API.", flush=True)
        print("====================================\n", flush=True)

        return True

    except requests.RequestException as erro:
        print(f"ERRO AO ENVIAR WHATSAPP: {erro}", flush=True)

        if erro.response is not None:
            print(
                f"Resposta de erro: {erro.response.text}",
                flush=True
            )

        print("====================================\n", flush=True)

        return False

def enviar_mensagem_whatsapp(numero, mensagem):

    try:
        response = requests.post(
            "http://evolution_api:8080/message/sendText/healthone",
            headers={
                "apikey": os.getenv("EVOLUTION_API_KEY"),
                "Content-Type": "application/json"
            },
            json={
                "number": numero,
                "text": mensagem
            },
            timeout=15
        )

        response.raise_for_status()

        print(
            f"Mensagem enviada para {numero}.",
            flush=True
        )

        return True

    except requests.RequestException as erro:
        print(
            f"Erro ao enviar mensagem para {numero}: {erro}",
            flush=True
        )

        return False



def agendamento(request):

    contexto = {
        "hoje": timezone.localdate()
    }

    if request.method == "POST":

        nome = request.POST.get("nome", "").strip()
        cpf = "".join(filter(str.isdigit, request.POST.get("cpf", "")))
        nascimento = request.POST.get("nascimento", "")
        telefone = "".join(
            filter(str.isdigit, request.POST.get("telefone", ""))
        )
        especialidade = request.POST.get("especialidade", "")
        data_texto = request.POST.get("data_consulta", "")

        # Validação dos campos
        if not all([
            nome,
            cpf,
            nascimento,
            telefone,
            especialidade,
            data_texto
        ]):
            contexto["erro"] = "Preencha todos os campos."
            return render(request, "agendamento.html", contexto)

        if len(cpf) != 11:
            contexto["erro"] = "Informe um CPF com 11 números."
            return render(request, "agendamento.html", contexto)

        if not telefone.startswith("55"):
            telefone = "55" + telefone

        try:
            data_consulta = date.fromisoformat(data_texto)
            data_nascimento = date.fromisoformat(nascimento)
        except ValueError:
            contexto["erro"] = "Informe datas válidas."
            return render(request, "agendamento.html", contexto)

        if data_consulta < timezone.localdate():
            contexto["erro"] = "Escolha uma data igual ou posterior a hoje."
            return render(request, "agendamento.html", contexto)

        # Localiza médicos da especialidade
        medicos = list(
            Medico.objects.filter(
                especialidade__nome__iexact=especialidade
            )
        )

        if not medicos:
            contexto["erro"] = (
                "Não há médicos cadastrados para essa especialidade."
            )
            return render(request, "agendamento.html", contexto)

        # Horários oferecidos pela clínica
        horarios = [
            "08:00",
            "09:00",
            "10:00",
            "11:00",
            "14:00",
            "15:00",
            "16:00",
            "17:00"
        ]

        # Consulta os horários já ocupados pelos médicos
        consultas_existentes = Consulta.objects.filter(
            medico__in=medicos,
            data_hora__date=data_consulta
        ).values_list("medico_id", "data_hora")

        ocupados = set()

        for medico_id, data_hora in consultas_existentes:

            if timezone.is_aware(data_hora):
                data_hora = timezone.localtime(data_hora)

            hora = data_hora.strftime("%H:%M")
            ocupados.add((medico_id, hora))

        # Mantém apenas horários com pelo menos um médico disponível
        horarios_disponiveis = []

        agora = timezone.now()

        for horario in horarios:

            data_hora_opcao = datetime.combine(
                data_consulta,
                time.fromisoformat(horario)
            )

            data_hora_opcao = timezone.make_aware(
                data_hora_opcao,
                timezone.get_current_timezone()
            )

            if data_hora_opcao <= agora:
                continue

            existe_medico_livre = any(
                (medico.id, horario) not in ocupados
                for medico in medicos
            )

            if existe_medico_livre:
                horarios_disponiveis.append(horario)

        if not horarios_disponiveis:
            contexto["erro"] = (
                "Não há horários disponíveis para essa data e especialidade. "
                "Escolha outra data."
            )
            return render(request, "agendamento.html", contexto)

        # Cancela solicitações anteriores ainda aguardando resposta
        # e cria o novo agendamento
        with transaction.atomic():

            Agendamento.objects.filter(
                telefone=telefone,
                status=Agendamento.Status.AGUARDANDO_HORARIO
            ).update(
                status=Agendamento.Status.CANCELADO
            )

            novo_agendamento = Agendamento.objects.create(
                nome=nome,
                cpf=cpf,
                data_nascimento=data_nascimento,
                telefone=telefone,
                especialidade=especialidade,
                dia=data_consulta.strftime("%A"),
                data_consulta=data_consulta,
                horarios_oferecidos=horarios_disponiveis,
                status=Agendamento.Status.AGUARDANDO_HORARIO
            )

        # Envia somente as opções disponíveis
        enviado = enviar_whatsapp(
            telefone,
            especialidade,
            data_consulta,
            horarios_disponiveis
        )

        if not enviado:

            novo_agendamento.status = Agendamento.Status.CANCELADO
            novo_agendamento.save(update_fields=["status"])

            contexto["erro"] = (
                "Não foi possível enviar as opções pelo WhatsApp. "
                "Tente novamente."
            )

            return render(request, "agendamento.html", contexto)

        contexto["sucesso"] = True

    return render(request, "agendamento.html", contexto)


@csrf_exempt
@require_POST
def webhook_evolution(request):
    try:
        dados = json.loads(request.body)

        # Aceita somente eventos de mensagens recebidas
        evento = dados.get("event", "").lower().replace("_", ".")

        if evento != "messages.upsert":
            return JsonResponse({"status": "ignored"})

        data = dados.get("data", {})
        key = data.get("key", {})

        # Ignora mensagens enviadas pela própria clínica
        if key.get("fromMe", False):
            return JsonResponse({"status": "ignored"})

        # Identifica o telefone do paciente
        telefone_jid = key.get("remoteJidAlt") or key.get("remoteJid", "")

        if "@s.whatsapp.net" not in telefone_jid:
            telefone_jid = key.get("remoteJid", "")

        telefone = "".join(
            filter(str.isdigit, telefone_jid.split("@")[0])
        )

        # Considera a possível ausência do nono dígito em números brasileiros.
        telefones_possiveis = [telefone]

        if telefone.startswith("55") and len(telefone) == 12:
            telefone_com_nono_digito = telefone[:4] + "9" + telefone[4:]
            telefones_possiveis.append(telefone_com_nono_digito)

        # Recupera a resposta enviada pelo paciente
        mensagem = data.get("message", {})
        resposta = mensagem.get("conversation", "").strip()

        if not resposta:
            resposta = (
                mensagem.get("extendedTextMessage", {})
                .get("text", "").strip()
            )

        print(
            f"Resposta recebida: telefone={telefone}, "
            f"mensagem={resposta}",
            flush=True
        )

        # Aceita somente respostas numéricas
        if not resposta.isdigit():
            return JsonResponse({
                "status": "ignored",
                "message": "Resposta não numérica."
            })

        opcao = int(resposta)

        with transaction.atomic():

            # Busca o último agendamento aguardando escolha
            agendamento = (
                Agendamento.objects
                .select_for_update()
                .filter(
                    telefone__in=telefones_possiveis,
                    status=Agendamento.Status.AGUARDANDO_HORARIO
                )
                .order_by("-criado_em")
                .first()
            )

            if agendamento is None:
                print(
                    "Nenhum agendamento encontrado. "
                    f"Telefones testados: {telefones_possiveis}",
                    flush=True
                )

                return JsonResponse({
                    "status": "error",
                    "message": "Nenhum agendamento aguardando horário."
                })

            print(
                f"Agendamento localizado: {agendamento.nome} | "
                f"Status: {agendamento.status} | "
                f"Data: {agendamento.data_consulta}",
                flush=True
            )

            horarios = agendamento.horarios_oferecidos


            if opcao == 0:

                agendamento.status = Agendamento.Status.CANCELADO

                agendamento.save(
                    update_fields=["status"]
                )

                mensagem_cancelamento = f"""
            Olá, {agendamento.nome}! 👋

            Seu agendamento foi cancelado conforme solicitado.

            🏥 Especialidade: {agendamento.especialidade}
            📅 Data: {agendamento.data_consulta.strftime("%d/%m/%Y")}

            Se desejar marcar uma nova consulta, basta acessar nosso sistema.

            Agradecemos o contato! 💙
            """

                transaction.on_commit(
                    lambda: enviar_mensagem_whatsapp(
                        agendamento.telefone,
                        mensagem_cancelamento
                    )
                )

                print(
                    f"Agendamento cancelado pelo paciente: {agendamento.nome}",
                    flush=True
                )

                return JsonResponse({
                    "status": "success",
                    "message": "Agendamento cancelado."
                })


            # Valida a opção de horário
            if opcao < 1 or opcao > len(horarios):
                return JsonResponse({
                    "status": "error",
                    "message": "Opção de horário inválida."
                })

            horario_escolhido = horarios[opcao - 1]

            # Procura médicos da especialidade
            medicos = Medico.objects.filter(
                especialidade__nome__iexact=agendamento.especialidade
            )

            data_hora = datetime.combine(
                agendamento.data_consulta,
                time.fromisoformat(horario_escolhido)
            )

            data_hora = timezone.make_aware(
                data_hora,
                timezone.get_current_timezone()
            )

            # Seleciona um médico que ainda tenha esse horário livre
            medico_disponivel = None

            for medico in medicos:
                ocupado = Consulta.objects.filter(
                    medico=medico,
                    data_hora=data_hora
                ).exists()

                if not ocupado:
                    medico_disponivel = medico
                    break

            if medico_disponivel is None:
                return JsonResponse({
                    "status": "error",
                    "message": "Esse horário não está mais disponível."
                })

            # Localiza ou cadastra o paciente
            paciente = Paciente.objects.filter(
                cpf=agendamento.cpf
            ).first()

            if paciente is None:
                paciente = Paciente.objects.create(
                    nome=agendamento.nome,
                    cpf=agendamento.cpf,
                    data_nascimento=agendamento.data_nascimento
                )

            print(
                f"Criando consulta: paciente={paciente.nome}, "
                f"médico={medico_disponivel.nome}, "
                f"data_hora={data_hora}",
                flush=True
            )
            # Cria a consulta
            Consulta.objects.create(
                medico=medico_disponivel,
                paciente=paciente,
                data_hora=data_hora
            )

            # Atualiza o agendamento
            agendamento.horario = horario_escolhido
            agendamento.status = Agendamento.Status.CONFIRMADO

            agendamento.save(
                update_fields=["horario", "status"]
            )
            # Mensagem de confirmação para o paciente
            mensagem_confirmacao = f"""
            Olá, {agendamento.nome}! 🎉

            Sua consulta foi confirmada com sucesso!

            🏥 Especialidade: {agendamento.especialidade}
            👨‍⚕️ Médico: {medico_disponivel.nome}
            📅 Data: {agendamento.data_consulta.strftime("%d/%m/%Y")}
            🕒 Horário: {horario_escolhido}

            Aguardamos você!

            Obrigado por escolher a HealthONE. 💙
            """

            transaction.on_commit(
                lambda: enviar_mensagem_whatsapp(
                    agendamento.telefone,
                    mensagem_confirmacao
                )
            )

        print(
            f"Agendamento confirmado: {agendamento.nome} - "
            f"{horario_escolhido} - Médico: {medico_disponivel.nome}",
            flush=True
        )

        return JsonResponse({
            "status": "success",
            "message": "Horário confirmado com sucesso."
        })

    except (json.JSONDecodeError, TypeError, ValueError) as erro:
        print(f"Erro ao processar webhook: {erro}", flush=True)

        return JsonResponse({
            "status": "error",
            "message": "Dados inválidos."
        }, status=400)

    except Exception as erro:
        print(f"Erro no processamento do agendamento: {erro}", flush=True)

        return JsonResponse({
            "status": "error",
            "message": "Não foi possível processar a resposta."
        }, status=500)
