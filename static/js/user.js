$(function () {
    // 添加刷新验证码按钮
    $('img.captcha').after(
        $('<a class="captcha-refresh js-captcha-refresh">看不清</a>')
    );

    // 点击刷新验证码
    $('.captcha-refresh').click(function () {
        var $form = $(this).parents('form');
        var url = location.protocol + "//" + window.location.hostname + ":"
            + location.port + "/captcha/refresh/";

        $.getJSON(url, {}, function (json) {
            $form.find('input[name="captcha_0"]').val(json.key);
            $form.find('img.captcha').attr('src', json.image_url);
        });
        return false;
    });
    
    // 点击验证码图片也可以刷新
    $('img.captcha').click(function() {
        $(this).siblings('.captcha-refresh').click();
    });
});
