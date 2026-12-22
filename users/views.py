from django.contrib.auth import authenticate, login, logout
from django.shortcuts import (
    get_object_or_404,
    redirect,
    render
)

from django.contrib import messages
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from interface.services.liste import paginer
from users.acces import technique_requise
from users.forms import AgentForm, LoginForm
from users.models import Agent
from users.services import STATUTS_AGENT, agents_du_superviseur

def _suite(request):
    """Page demandée avant la connexion (`?next=`), si elle est sur ce site ; sinon l'accueil selon le rôle."""
    suite = request.POST.get('next') or request.GET.get('next') or ''
    if suite and url_has_allowed_host_and_scheme(suite, allowed_hosts={request.get_host()},
                                                   require_https=request.is_secure()):
        return suite
    return 'accueil'


def login_view(request):
    """Connexion par téléphone et mot de passe (page de démarrage de la PWA, `users/login.html`)."""
    if request.user.is_authenticated:
        return redirect(_suite(request))

    form = LoginForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = authenticate(request, phone_number=form.cleaned_data['phone_number'],
                            password=form.cleaned_data['password'])
        if user is not None:
            login(request, user)
            return redirect(_suite(request))
        messages.error(request, 'Numéro de téléphone ou mot de passe incorrect.')

    return render(request, 'users/login.html', {
        'form': form,
        'next': request.POST.get('next') or request.GET.get('next', ''),
    })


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


@technique_requise
@require_POST
def agent_activer(request, pk):
    """Désactiver (`actif=0`) ou réactiver (`actif=1`) un agent. Un agent désactivé reste dans l'historique des
    rapports mais ne se propose plus ; la page demande confirmation avant de désactiver."""
    agent = get_object_or_404(Agent, pk=pk, superviseur=request.user)
    agent.actif = request.POST.get('actif') == '1'
    agent.save(update_fields=['actif'])
    messages.success(request, f"{agent} est réactivé." if agent.actif
                     else f"{agent} est désactivé : il ne se propose plus dans les rapports.")
    return redirect('agent_update', pk=agent.pk)
