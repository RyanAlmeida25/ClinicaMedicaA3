from django.db import models
from django.conf import settings


class Especialidade(models.Model):
    nome = models.CharField(max_length=100)

    def __str__(self):
        return self.nome


class Medico(models.Model):
    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="medico"
    )

    nome = models.CharField(max_length=100)
    crm = models.CharField(max_length=20)

    especialidade = models.ForeignKey(
        Especialidade,
        on_delete=models.CASCADE
    )

    def __str__(self):
        return f"{self.nome} - {self.crm} - {self.especialidade.nome}"


class Paciente(models.Model):
    nome = models.CharField(max_length=100)
    cpf = models.CharField(max_length=14)
    data_nascimento = models.DateField()

    def __str__(self):
        return f"{self.nome} - {self.cpf}"


class Consulta(models.Model):
    medico = models.ForeignKey(Medico, on_delete=models.CASCADE)
    paciente = models.ForeignKey(Paciente, on_delete=models.CASCADE)
    data_hora = models.DateTimeField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["medico", "data_hora"],
                name="consulta_medico_horario_unico"
            )
        ]

    def __str__(self):
        return (
            f"Consulta: {self.medico.nome} com "
            f"{self.paciente.nome} em {self.data_hora}"
        )



class Agendamento(models.Model):

    class Status(models.TextChoices):
        AGUARDANDO_HORARIO = "AGUARDANDO", "Aguardando escolha de horário"
        CONFIRMADO = "CONFIRMADO", "Confirmado"
        CANCELADO = "CANCELADO", "Cancelado"

    nome = models.CharField(max_length=100)
    cpf = models.CharField(max_length=11, blank=True, default="")
    data_nascimento = models.DateField()
    telefone = models.CharField(max_length=20)
    especialidade = models.CharField(max_length=100)

    # Mantido para preservar os agendamentos antigos
    dia = models.CharField(max_length=30, blank=True, default="")

    # Nova data escolhida pelo paciente
    data_consulta = models.DateField(null=True, blank=True)

    horario = models.CharField(
        max_length=10,
        blank=True,
        null=True
    )
    horarios_oferecidos = models.JSONField(
    default=list,
    blank=True
    )

    status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.AGUARDANDO_HORARIO
    )

    criado_em = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.nome} - {self.especialidade} - {self.data_consulta or self.dia}"
