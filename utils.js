const axios = require('axios')
const instance = axios.create({
  withCredentials: true
})
// 请求拦截器
instance.interceptors.request.use(
  config => {
    // 可以在这里添加token
    // const token = getToken();
    // if (token) {
    //   config.headers['Authorization'] = 'Bearer ' + token;
    // }
    return config;
  },
  error => {
    // 请求错误处理
    return Promise.reject(error);
  }
);
// 添加响应拦截器
instance.interceptors.response.use(
  function(response) {
    // 对响应数据做处理，例如只返回data部分
    const res = response.data;
    // 如果返回的状态码为200，说明成功，可以直接返回数据
    // if (res.code === 200) {
      return res;
    // } else {
    //   // 其他状态码都当作错误处理
    //   return Promise.reject(res || 'error');
    // }
  },
  function(error) {
    // // 服务器状态码不为200时的错误处理
    console.error(error.message)
    return Promise.reject(error);
  }
);

exports.instance = instance