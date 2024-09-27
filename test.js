const { instance } = require('./utils.js')

instance.post('http://192.168.0.200/login/js', {}, {
  headers: {
    Cookie: 'shiro.session=6a7dc017-ffdb-435c-9f5c-94b515024e5f'
  }
})
  .then(res => {
    console.log(res)
  }).catch(error => {})