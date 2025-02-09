/**
 * 任务名称
 * name: serv00注册查询
 * 定时规则
 * cron: 0 9,15 * * *
 */
const { Env } = require('../Env');
const $ = new Env('serv00注册查询');
const notify = $.isNode() ? require('../sendNotify') : '';

const { JSDOM } = require("jsdom");

const serv00_url = 'https://www.serv00.com';
(async () => {
  try {
    $.get({url: serv00_url}, async (err, resp, data)=>{
      const dom = new JSDOM(data);
      const $btn = dom.window.document.querySelector('span.button.is-large.is-flexible')
      const text = $btn.textContent.match(/(\d+)\s\/\s(\d+)/)[0]
      // 企业微信机器人消息推送
      await notify.sendNotify($.name, `${text}\n${serv00_url}`);
    });
  } catch (error) {
    console.error('数据获取失败:', error);
  }
})();
