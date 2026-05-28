from django.shortcuts import get_object_or_404, render, redirect
from django.http import HttpResponse
from django.contrib.auth.models import User
from django.contrib import messages
from django.db.models import Q
from .models import Room, Topic, Message, UserProfile
from .forms import RoomForm, UserForm, UserProfileForm
from django.contrib.auth import authenticate,login,logout
from django.contrib.auth.decorators import login_required 
from django.contrib.auth.forms import UserCreationForm

def loginPage(request):
    page='login'
    if request.user.is_authenticated:
        return redirect('home')
    
    if request.method=="POST":
        username=request.POST.get('username', '').lower()
        password=request.POST.get('password')

        if not User.objects.filter(username=username).exists():
            messages.error(request,'user does not exist')
        user= authenticate(request,username=username,password=password)
        if user is not None:
            login(request,user)
            return redirect('home')
        else:
            messages.error(request,'username or paasword incorrect')
    context={'page':page}
    return render(request, 'base/login_register.html',context)


def logoutUser(request):
    logout(request)
    return redirect('home')

def registerPage(request):
    page='register'
    form=UserCreationForm()

    if request.method=='POST':
        form=UserCreationForm(request.POST)
        if form.is_valid():
            user=form.save(commit=False)
            user.username=user.username.lower()
            user.save()
            UserProfile.objects.get_or_create(user=user)
            login(request,user)
            return redirect('home')
        else:
            messages.error(request,'An error occured during registration')

    
    context={'form':form, 'page':page}
    return render (request,'base/login_register.html',context)



def home(request):
    q=request.GET.get('q') if request.GET.get('q')!= None else ""
    rooms=Room.objects.filter(
        Q(topic__name__icontains=q) |
        Q(name__icontains=q) |
        Q(description__icontains=q)
    )
    topics =Topic.objects.all()

    room_count=rooms.count()
    room_messages= Message.objects.filter(
        Q(room__topic__name__icontains=q) |
        Q(room__name__icontains=q) |
        Q(body__icontains=q)
    )
    context={"rooma":rooms,'topics':topics,'room_count':room_count, 'room_messages':room_messages,}
    return render(request, 'base/home.html',context)

def room(request, pk):
    room=get_object_or_404(Room, id=pk)

    room_messages= room.message_set.all().order_by('-created')
    participants= room.participants.all()
    if request.method=="POST":
        if not request.user.is_authenticated:
            return redirect('logins')
        body = request.POST.get('body', '').strip()
        if not body:
            messages.error(request, 'Message cannot be empty')
            return redirect('room', pk=room.id)
        Message.objects.create(
            user=request.user,
            room=room,
            body=body

        )
        room.participants.add(request.user)
        return redirect('room', pk=room.id)

    context={"room":room, 'room_messages': room_messages,'participants': participants}
    return render(request, 'base/room.html',context)

def userProfile(request,username):
   
    user=get_object_or_404(User, username=username.lower())
    UserProfile.objects.get_or_create(user=user)
    rooms=user.room_set.all()
    room_messages= user.message_set.all()
    topics =Topic.objects.all()
    context={"user":user,'rooma':rooms,'room_messages':room_messages,'topics':topics}
    return render(request, 'base/profile.html',context)


@login_required(login_url='logins')
def createRoom(request):
    form=RoomForm()
    topics =Topic.objects.all()
    if request.method =='POST':
        topic_name=request.POST.get('topic', '').strip()
        name = request.POST.get('name', '').strip()
        if not topic_name or not name:
            messages.error(request, 'Room name and topic are required')
            return redirect('create-room')
        topic,created =Topic.objects.get_or_create(name=topic_name)

        room = Room.objects.create(
            host=request.user,
            topic=topic,
            name=name,
            description=request.POST.get('description', '').strip(),
        )
        room.participants.add(request.user)
        return redirect('home')

    context={'form':form, 'topics':topics}
    return render(request,'base/room_form.html',context)


@login_required(login_url='logins')
def updateRoom(request,pk):
    room =get_object_or_404(Room, id=pk)
    form= RoomForm(instance=room)
    topics =Topic.objects.all()
    if request.user!=room.host:
        return HttpResponse("Only room owner can update the room")

    if request.method=='POST':
        topic_name=request.POST.get('topic', '').strip()
        name = request.POST.get('name', '').strip()
        if not topic_name or not name:
            messages.error(request, 'Room name and topic are required')
            return redirect('update-room', pk=room.id)
        topic,created =Topic.objects.get_or_create(name=topic_name)
        room.name=name
        room.topic= topic
        room.description=request.POST.get('description', '').strip()
        room.save()
        return redirect('home')
    context={'form':form, 'topics':topics, 'room':room}
    return render(request,'base/room_form.html',context)

@login_required(login_url='logins')
def deleteRoom(request,pk):
    room =get_object_or_404(Room, id=pk)

    if request.user!=room.host:
        return HttpResponse("Only room owner can delete the room")
   
    if request.method =="POST":
       room.delete()
       return redirect('home')
    return render(request,'base/delete.html',{'obj':room}) 


@login_required(login_url='logins')
def deleteMessage(request,pk):
    message =get_object_or_404(Message, id=pk)

    if request.user!=message.user:
        return HttpResponse("Only message owner can delete the message")
   
    if request.method =="POST":
       room_id = message.room.id
       message.delete()
       return redirect('room', pk=room_id)
    return render(request,'base/delete.html',{'obj':message}) 


@login_required(login_url='logins')
def updateUser(request):
    user_profile, _ = UserProfile.objects.get_or_create(user=request.user)
    user_form = UserForm(instance=request.user)
    profile_form = UserProfileForm(instance=user_profile)

    if request.method == 'POST':
        user_form = UserForm(request.POST, instance=request.user)
        profile_form = UserProfileForm(request.POST, request.FILES, instance=user_profile)

        if user_form.is_valid() and profile_form.is_valid():
            user = user_form.save(commit=False)
            user.username = user.username.lower()
            user.save()
            profile_form.save()
            return redirect('user-profile', username=request.user.username)

    context = {'user_form': user_form, 'profile_form': profile_form}
    return render(request, 'base/update-user.html', context)
