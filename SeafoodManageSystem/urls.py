"""
URL configuration for SeafoodManageSystem project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.0/topics/http/urls/
"""
from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView # [新增] 引入重定向视图

urlpatterns = [
    path("admin/", admin.site.urls),

    path("user/", include('user.urls')),
    path("home/", include('home.urls')),
    path("seafood/", include('seafood.urls')),
    path("aihelper/", include('aihelper.urls')),
    path("captcha/", include('captcha.urls')),

    # [新增] 根路径重定向：访问 http://127.0.0.1:8000/ 时自动跳转到 /user/login/
    path('', RedirectView.as_view(url='/user/login/')),
]