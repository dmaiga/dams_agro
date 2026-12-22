from django.contrib.auth import authenticate, login, logout
from django.shortcuts import (
    get_object_or_404,
    redirect,
    render
)

from django.contrib import messages

from interface.services.liste import paginer
from users.acces import technique_requise
from users.forms import AgentForm, LoginForm
from users.models import Agent
from users.services import STATUTS_AGENT, agents_du_superviseur

def login_view(request):

    if request.user.is_authenticated:
        return redirect('accueil')

    form = LoginForm()

    if request.method == 'POST':

        form = LoginForm(request.POST)

        if form.is_valid():

            phone_number = form.cleaned_data['phone_number']

            password = form.cleaned_data['password']

            user = authenticate(
                request,
                phone_number=phone_number,
                password=password
            )

            if user is not None:

                login(request, user)

                # Accueil de l'interface téléphone, selon le rôle (interface/views.py).
                return redirect('accueil')

            messages.error(
                request,
                'Identifiants invalides.'
            )

    context = {
        'form': form
    }

    return render(
        request,
        'users/login.html',
        context
    )


def logout_view(request):

    logout(request)

    return redirect('login')


@technique_requise
def agent_list(request):
    recherche = request.GET.get('q', '').strip()
    statut = request.GET.get('statut', STATUTS_AGENT[0][0])
    if statut not in dict(STATUTS_AGENT):
        statut = STATUTS_AGENT[0][0]
    page, parametres = paginer(request, agents_du_superviseur(request.user, recherche, statut))
    return render(request, 'users/agents/agent_list.html', {
        'page': page,
        'parametres': parametres,
        'recherche': recherche,
        'statut': statut,
        'statuts': STATUTS_AGENT,
        'a_des_agents': request.user.agents.exists(),
    })


@technique_requise
def agent_create(request):
    form = AgentForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        agent = form.save(commit=False)
        agent.superviseur = request.user
        agent.save()
        messages.success(request, f"{agent} est ajouté à vos agents.")
        return redirect('agent_list')
    return render(request, 'users/agents/agent_form.html', {'form': form})


@technique_requise
def agent_update(request, pk):
    # Un agent d'un autre superviseur donne 404 (pas de fuite par l'URL).
    agent = get_object_or_404(Agent, pk=pk, superviseur=request.user)
    form = AgentForm(request.POST or None, instance=agent)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f"{agent} est modifié.")
        return redirect('agent_list')
    return render(request, 'users/agents/agent_form.html', {'form': form, 'agent': agent})
